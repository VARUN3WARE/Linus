"""`linus ready` end to end against the in-memory GitHub: read-only, bounded, honest."""

import json
import re
import subprocess
from datetime import datetime, timedelta, timezone

from typer.testing import CliRunner

from linus import cli, drafts, launchpad, sandbox
from linus.launchpad import FAIL

README = """# widgets

widgets is a small Python library for drawing widgets in the terminal, for people writing CLIs.

## Installation

```bash
pip install widgets
```

## Usage

```python
from widgets import box
```
"""

PYPROJECT = '[project]\nname = "widgets"\n[tool.pytest.ini_options]\ntestpaths = ["tests"]\n'


def ago(days: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def healthy_repo(fake) -> dict:
    repo = fake.add_repo("acme/widgets")
    repo |= {"description": "Terminal widgets", "topics": ["python"],
             "license": {"spdx_id": "MIT", "name": "MIT License"}, "readme": ("README.md", README),
             "releases": [{"tag_name": "v0.2.0", "published_at": ago(10)}]}
    repo["files"] |= {
        "README.md": README, "LICENSE": "MIT", "pyproject.toml": PYPROJECT, "widgets/__init__.py": "",
        "tests/test_widgets.py": "", "CONTRIBUTING.md": "## Tests\n\n    pytest\n\n## Using AI tools\nok\n",
        "SECURITY.md": "Mail sec@acme.dev", ".github/ISSUE_TEMPLATE/bug.md": "bug",
        ".github/pull_request_template.md": "pr",
        ".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: pytest -q\n",
    }
    fake.add_issue("acme/widgets", "Add a border", "acme", "OWNER", labels=("good first issue",),
                   body="- [ ] double border", created_at=ago(30))
    return repo


def fresh_repo(fake) -> dict:
    repo = fake.add_repo("acme/widgets")
    repo["files"] |= {"widgets/core.py": "", "tests/test_core.py": "", "pyproject.toml": PYPROJECT}
    return repo


def env(monkeypatch, tmp_path, fake, token="tok"):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LINUS_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("GITHUB_TOKEN", token)
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.setattr(cli, "_ready_client", lambda settings: fake.client(token))
    monkeypatch.setattr(cli, "_write_client", lambda settings: fake.client(token))


def run(*args):
    result = CliRunner().invoke(cli.app, ["ready", *args])
    result.flat = " ".join(result.output.split())  # rich wraps at 80 columns under CliRunner
    return result


def test_healthy_repo_is_read_only_and_bounded(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets")

    assert result.exit_code == 0, result.output
    assert {r.method for r in fake_github.requests} == {"GET"}
    assert len(fake_github.requests) <= 35
    assert "Nothing to fix" in result.flat
    written = [p.relative_to(tmp_path / "state").as_posix() for p in (tmp_path / "state").rglob("*") if p.is_file()]
    assert written == ["repos/acme__widgets/ready.json"]


def test_without_a_token_the_reply_checks_are_capped(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    for n in range(15):
        item = fake_github.add_issue("acme/widgets", f"question {n}", f"user{n}", created_at=ago(5))
        fake_github.add_comment("acme/widgets", item["number"], "acme", "OWNER")
    env(monkeypatch, tmp_path, fake_github, token="")

    result = run("acme/widgets")

    assert result.exit_code == 0, result.output
    assert len(fake_github.requests) <= 25
    assert re.search(r"\b\d+ more not checked \(add a GITHUB_TOKEN", result.flat), result.flat


def test_no_keys_no_docker_still_works(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    def boom(*a, **k):
        raise AssertionError("must not be called")

    monkeypatch.setattr(cli, "Jev", boom)
    monkeypatch.setattr(sandbox, "pytest", boom)
    monkeypatch.setattr(sandbox, "image_id", boom)

    result = run("acme/widgets")
    assert result.exit_code == 0, result.output
    assert "JEV" not in result.flat  # no key: no model talk at all


def test_bad_input_and_missing_repo(monkeypatch, tmp_path, fake_github):
    env(monkeypatch, tmp_path, fake_github)
    missing = run("acme/nope")
    assert missing.exit_code == 1 and "Can't open" in missing.flat
    assert run("acme/widgets", "--promise", "9x").exit_code == 2
    assert run("not-a-repo").exit_code == 2


def test_json_output(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets", "--json")

    data = json.loads(result.output)
    for key in ("repo", "default_branch", "checked_at", "promise_hours", "promise_is_default", "gates", "checks",
                "waiting", "unchecked", "outside_merged", "next", "calls", "rate_remaining", "verify"):
        assert key in data, key
    assert data["gates"]["use"] == {"pass": 1, "fail": 0, "unknown": 0}


def test_the_promise_is_saved(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    first = run("acme/widgets")
    assert "(a default; set yours with --promise)" in first.flat
    run("acme/widgets", "--promise", "2d")
    again = run("acme/widgets")
    assert "you aim to reply within 2 days" in again.flat and "a default" not in again.flat


def test_an_overdue_newcomer_is_the_next_step(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.add_issue("acme/widgets", "Install fails on 3.13", "newdev", "FIRST_TIME_CONTRIBUTOR",
                          created_at=ago(4))
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets")

    assert 'Next: reply to @newdev on #2 "Install fails on 3.13"' in result.flat
    assert "their first issue here" in result.flat


def test_draft_writes_reviewable_files_and_never_overwrites(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    plain = run("acme/widgets")
    calls_plain = len(fake_github.requests)

    out = tmp_path / "drafts"
    result = run("acme/widgets", "--draft", str(out))

    assert result.exit_code == 0, result.output
    assert len(fake_github.requests) - calls_plain == calls_plain  # drafting makes no extra calls
    contributing = (out / "CONTRIBUTING.md").read_text()
    assert "    pytest" in contributing and "3 days" in contributing
    assert (out / ".github/pull_request_template.md").exists()
    assert (out / ".github/ISSUE_TEMPLATE/bug_report.md").exists()
    assert "TODO(you)" in (out / "SECURITY.md").read_text()
    assert "commit and push them yourself" in result.flat
    assert plain.exit_code == 0

    (out / "CONTRIBUTING.md").write_text("mine")
    again = run("acme/widgets", "--draft", str(out))
    assert (out / "CONTRIBUTING.md").read_text() == "mine"
    assert "Skipped (already there, left unchanged): CONTRIBUTING.md" in again.flat


def test_draft_refuses_a_clone_of_another_repo(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    clone = tmp_path / "other"
    clone.mkdir()
    subprocess.run(["git", "init", "-q", str(clone)], check=True)
    subprocess.run(["git", "-C", str(clone), "remote", "add", "origin", "https://github.com/other/repo"], check=True)

    result = run("acme/widgets", "--draft", str(clone / "out"))

    assert result.exit_code == 2 and "other/repo" in result.flat
    assert not (clone / "out").exists() and fake_github.requests == []


def test_draft_accepts_its_own_clone():
    assert drafts.origin_repo("git@github.com:Acme/Widgets.git") == "Acme/Widgets"
    assert drafts.origin_repo("https://github.com/acme/widgets") == "acme/widgets"
    assert drafts.origin_repo("ssh://git@github.com/acme/widgets.git/") == "acme/widgets"
    assert drafts.origin_repo("https://gitlab.com/acme/widgets") is None


def test_a_committed_draft_security_file_still_flags_its_placeholder(fake_github):
    fresh_repo(fake_github)
    now = datetime.now(timezone.utc)
    snap = launchpad.gather(fake_github.client(), "acme/widgets", now=now)
    rendered = drafts.render(snap, launchpad.assess(snap, now=now))
    snap.paths.append("SECURITY.md")
    snap.files["SECURITY.md"] = rendered["SECURITY.md"]
    check = launchpad.assess(snap, now=now).check("placeholders")
    assert check.outcome == FAIL and "SECURITY.md" in check.how


def test_status_shows_readiness(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    empty = CliRunner().invoke(cli.app, ["status"])
    assert "linus ready" in empty.output and "linus init" in empty.output

    run("acme/widgets")
    after = CliRunner().invoke(cli.app, ["status"])
    flat = " ".join(after.output.split())
    assert "acme/widgets · as of" in flat and "No repos yet" not in flat


def test_init_points_to_ready(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    monkeypatch.setattr(cli, "GitHub", lambda token: fake_github.client())

    result = CliRunner().invoke(cli.app, ["init", "acme/widgets", "--no-sandbox"])

    assert result.exit_code == 0, result.output
    assert "linus ready acme/widgets" in " ".join(result.output.split())


def test_rate_limit_left_is_shown(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.remaining = 43
    env(monkeypatch, tmp_path, fake_github)
    assert "43 left this hour" in run("acme/widgets").flat


def test_bridge_to_bounties_after_an_outside_merge(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.add_issue("acme/widgets", "Fix typo", "newdev", "CONTRIBUTOR", pr=True, state="closed",
                          merged_at=ago(3))
    env(monkeypatch, tmp_path, fake_github)
    result = run("acme/widgets")
    assert "outside contributors (1 merged PRs from others" in result.flat and "linus init acme/widgets" in result.flat


# -- --verify (sandbox and git mocked) -----------------------------------------------------------

def _verify_env(monkeypatch, outcome="pass", image="linus-sandbox-acme-widgets", infra=False):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[:2] == ["git", "clone"]:
            from pathlib import Path
            Path(cmd[-1]).mkdir(parents=True)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        return subprocess.CompletedProcess(cmd, 0, "abc1234\n", "")

    def fake_pytest(tree, targets, label, roots=None):
        if infra:
            raise sandbox.InfrastructureError("docker run failed")
        calls.append(("pytest", targets))
        failed = 0 if outcome == "pass" else 2
        return sandbox.RunResult(label, "pytest", 0 if outcome == "pass" else 1, 14, failed, 0, 1.0, False, "",
                                 ["tests/test_a.py::test_x", "tests/test_a.py::test_y"][:failed], [])

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(sandbox, "use_repo_image", lambda repo: image)
    monkeypatch.setattr(sandbox, "image_id", lambda: "sha256:x")
    monkeypatch.setattr(sandbox, "pytest", fake_pytest)
    return calls


def test_verify_pass_fail_and_infrastructure(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    calls = _verify_env(monkeypatch, "pass")
    data = json.loads(run("acme/widgets", "--verify", "--json").output)
    check = next(c for c in data["checks"] if c["id"] == "verify")
    assert check["outcome"] == "pass" and "14 passed" in check["how"] and "main@abc1234" in check["how"]
    assert ("pytest", ["tests"]) in calls and data["verify"]["sha"] == "abc1234"

    _verify_env(monkeypatch, "fail")
    data = json.loads(run("acme/widgets", "--verify", "--json").output)
    check = next(c for c in data["checks"] if c["id"] == "verify")
    assert check["outcome"] == "fail" and "test_x" in check["how"]
    assert any(s["id"] == "verify" for s in data["next"])

    _verify_env(monkeypatch, infra=True)
    result = run("acme/widgets", "--verify", "--json")
    assert result.exit_code == 0
    check = next(c for c in json.loads(result.output)["checks"] if c["id"] == "verify")
    assert check["outcome"] == "unknown" and "sandbox failed" in check["how"]


def test_verify_wants_init_when_dependencies_are_missing(monkeypatch, tmp_path, fake_github):
    repo = healthy_repo(fake_github)
    repo["files"]["pyproject.toml"] = PYPROJECT + '\n[project.optional-dependencies]\nx = []\n'
    repo["files"]["requirements.txt"] = "attrs\n"
    env(monkeypatch, tmp_path, fake_github)
    calls = _verify_env(monkeypatch, image=sandbox.BASE_IMAGE)

    data = json.loads(run("acme/widgets", "--verify", "--json").output)

    check = next(c for c in data["checks"] if c["id"] == "verify")
    assert check["outcome"] == "unknown" and "linus init acme/widgets" in check["how"]
    assert calls == []  # nothing cloned, nothing run


def test_verify_targets():
    paths = ["tests/unit/test_a.py", "tests/test_b.py", "src/x.py"]
    assert launchpad.verify_targets("uv run pytest -q tests/unit", paths) == ["tests/unit"]
    assert launchpad.verify_targets("pytest", paths) == ["tests"]
    assert launchpad.verify_targets("python -m pytest -x", ["test_x.py"]) == []


def test_gather_reads_the_account_defaults_repo(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    defaults = fake_github.add_repo("acme/.github")
    defaults["files"] |= {"CONTRIBUTING.md": "Run `pytest` before a PR.\n", "SECURITY.md": "Mail sec@acme.dev\n"}
    env(monkeypatch, tmp_path, fake_github)

    data = json.loads(run("acme/widgets", "--json").output)

    checks = {c["id"]: c for c in data["checks"]}
    assert checks["contributing"]["outcome"] == "pass" and "acme/.github" in checks["contributing"]["how"]
    assert checks["security"]["outcome"] == "pass"
    assert data["calls"] <= 35


def test_a_renamed_repo_is_followed(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.moved["acme/old-widgets"] = "acme/widgets"
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LINUS_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.setattr(cli, "GitHub", lambda token, **kw: type(fake_github.client())(
        token, transport=fake_github.client()._http._transport, sleep=lambda s: None, **kw))

    result = run("acme/old-widgets")

    assert result.exit_code == 0, result.output
    assert "acme/old-widgets has moved to acme/widgets" in result.flat


def test_a_server_error_is_not_a_rate_limit(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.fail = re.compile(r"/git/trees/")
    env(monkeypatch, tmp_path, fake_github)

    data = json.loads(run("acme/widgets", "--json").output)

    checks = {c["id"]: c for c in data["checks"]}
    assert "502" in checks["test-command"]["how"]
    assert checks["license"]["outcome"] == "pass" and checks["readme"]["outcome"] == "pass"
    assert "rate limit" not in json.dumps(data)


def test_an_empty_repo_gets_drafts(monkeypatch, tmp_path, fake_github):
    repo = fake_github.add_repo("acme/widgets")
    repo["empty"] = True
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets", "--draft", str(tmp_path / "d"))

    assert result.exit_code == 0, result.output
    assert "Nothing has been pushed yet" in result.flat
    assert (tmp_path / "d" / "CONTRIBUTING.md").exists()


def test_a_truncated_tree_is_unknown_and_drafts_nothing(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)["truncated"] = True
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets", "--draft", str(tmp_path / "d"))

    assert "couldn't list the repo's files" in result.flat
    assert not (tmp_path / "d").exists() or not any((tmp_path / "d").iterdir())


def test_markup_in_repo_text_never_breaks_the_output(monkeypatch, tmp_path, fake_github):
    repo = healthy_repo(fake_github)
    repo["description"] = "[/] [bold]x"
    repo["readme"] = ("README.md", README.replace("# widgets", "# Widgets [/]"))
    fake_github.add_issue("acme/widgets", "[/red] broken", "newdev", created_at=ago(5))
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets", "--all")

    assert result.exit_code == 0, result.output
    assert "[/] [bold]x" in result.output


# -- --pr: a draft pull request with the starter files ---------------------------------------------

def test_pr_opens_one_draft_with_the_missing_files_and_is_idempotent(monkeypatch, tmp_path, fake_github):
    repo = fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    result = run("acme/widgets", "--pr")

    assert result.exit_code == 0, result.output
    pulls = [i for i in repo["issues"] if "pull_request" in i]
    assert len(pulls) == 1 and pulls[0]["draft"] is True and pulls[0]["head"]["ref"] == "linus/starter-files"
    assert pulls[0]["title"] == "Add starter files for contributors"
    files = {e["path"] for e in repo["trees"][-1]["tree"]}
    assert {"CONTRIBUTING.md", "SECURITY.md", ".github/pull_request_template.md"} <= files
    assert repo["commits"][-1]["parents"] == ["sha-main"]
    assert "TODO(you)" in pulls[0]["body"] and "SECURITY.md" in pulls[0]["body"]
    assert "Opened a draft pull request" in result.flat

    again = run("acme/widgets", "--pr")
    assert again.exit_code == 0 and "already open" in again.flat
    assert len([i for i in repo["issues"] if "pull_request" in i]) == 1


def test_pr_without_workflow_permission_leaves_the_workflow_out(monkeypatch, tmp_path, fake_github):
    repo = fresh_repo(fake_github)
    repo["files"][".github/workflows/lint.yml"] = "jobs: {}"   # CI exists but runs no tests: no draft
    repo["files"].pop(".github/workflows/lint.yml")              # no CI at all: tests.yml is drafted
    repo["deny_workflows"] = True
    env(monkeypatch, tmp_path, fake_github)

    data = json.loads(run("acme/widgets", "--pr", "--json").output)

    assert data["pull_request"]["left_out"] == [".github/workflows/tests.yml"]
    assert ".github/workflows/tests.yml" not in {e["path"] for e in repo["trees"][-1]["tree"]}


def test_pr_needs_a_token_and_a_repo_with_commits(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github, token="")
    assert run("acme/widgets", "--pr").exit_code == 2

    empty = fake_github.add_repo("acme/empty")
    empty["empty"] = True
    env(monkeypatch, tmp_path, fake_github)
    result = run("acme/empty", "--pr")
    assert result.exit_code == 1 and "push a first commit" in result.flat


def test_without_pr_nothing_is_written(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets", "--draft", str(tmp_path / "d"))
    assert {r.method for r in fake_github.requests} == {"GET"}



def test_a_failed_pr_leaves_no_branch_and_a_rerun_works(monkeypatch, tmp_path, fake_github):
    repo = fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    original = fake_github.handle

    def no_pr_create(request):
        if request.method == "POST" and request.url.path.endswith("/pulls"):
            import httpx
            return httpx.Response(403, json={"message": "Resource not accessible by personal access token"})
        return original(request)

    monkeypatch.setattr(fake_github, "handle", no_pr_create)
    first = run("acme/widgets", "--pr")
    assert first.exit_code == 1 and "No pull request opened" in first.flat
    assert "linus/starter-files" not in repo.get("branches", {})

    monkeypatch.setattr(fake_github, "handle", original)
    again = run("acme/widgets", "--pr")
    assert again.exit_code == 0 and "Opened a draft pull request" in again.flat


def test_pr_with_nothing_to_add_exits_cleanly(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    result = run("acme/widgets", "--pr")
    assert result.exit_code == 0 and "No pull request needed" in result.flat


def test_pr_on_a_truncated_tree_says_why(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)["truncated"] = True
    env(monkeypatch, tmp_path, fake_github)
    result = run("acme/widgets", "--pr")
    assert result.exit_code == 1 and "couldn't list the repo's files" in result.flat



def test_published_rules_decide_whether_good_first_issues_are_protected(monkeypatch, tmp_path, fake_github):
    from linus import policy
    repo = healthy_repo(fake_github)
    fake_github.add_issue("acme/widgets", "Tiny fix", "acme", "OWNER", labels=("good first issue", "bounty"),
                          body="- [ ] do it")
    # The copy `init` wrote has cold_start; the published one (what `close` reads) doesn't.
    local = tmp_path / "state" / "repos" / "acme__widgets" / "bounty.yml"
    local.parent.mkdir(parents=True)
    local.write_text(policy.starter(100))
    repo["files"][".github/bounty.yml"] = policy.starter(100).split("cold_start:")[0]
    env(monkeypatch, tmp_path, fake_github)

    data = json.loads(run("acme/widgets", "--json").output)

    check = next(c for c in data["checks"] if c["id"] == "bounty-on-gfi")
    assert check["outcome"] == "fail"


def test_release_nudge_reads_the_compare_endpoint(monkeypatch, tmp_path, fake_github):
    repo = healthy_repo(fake_github)
    repo["releases"] = [{"tag_name": "v0.1.0", "published_at": ago(60)}]
    repo["compare"] = {"ahead_by": 14}
    env(monkeypatch, tmp_path, fake_github)
    result = run("acme/widgets")
    assert "14 commits since v0.1.0 (60 days ago)" in result.flat
    assert len(fake_github.requests) <= 35



def test_a_pasted_github_link_works(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    assert run("https://github.com/acme/widgets").exit_code == 0
    assert run("https://github.com/acme/widgets.git").exit_code == 0
    assert cli._repo_arg("github.com/acme/widgets/issues/3") == "acme/widgets"


def test_day_zero_bundles_the_draftable_fixes(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    data = json.loads(run("acme/widgets", "--json").output)
    draft = next(s for s in data["next"] if s["kind"] == "draft")
    assert "--draft" in draft["fix"] and "push" in draft["fix"] and len(draft["fixes"]) >= 2
    assert not {s["id"] for s in data["next"]} & set(draft["fixes"])
    verify = next(c for c in data["checks"] if c["id"] == "verify")
    assert verify["counted"] is False and data["gates"]["run"]["unknown"] == 0


# -- round 2: the re-run loop ----------------------------------------------------------------------

def test_draft_then_push_then_fixed(monkeypatch, tmp_path, fake_github):
    repo = fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)

    first = run("acme/widgets")
    assert "Since your last check" not in first.flat and "No change since" not in first.flat

    clone = tmp_path / "widgets"
    drafted = json.loads(run("acme/widgets", "--draft", str(clone), "--json").output)
    step = next(s for s in drafted["next"] if s["kind"] == "draft")
    count = len(drafted["drafts"]["written"])
    assert step["title"].startswith(f"push the {count} starter files") and "git push" in step["fix"]

    again = json.loads(run("acme/widgets", "--json").output)
    step = next(s for s in again["next"] if s["kind"] == "draft")
    assert step["title"].startswith("push the") and str(clone) in step["fix"]
    assert again["since_last"]["drafted_not_pushed"] is True

    for path in ("CONTRIBUTING.md", "SECURITY.md", ".github/pull_request_template.md",
                 ".github/ISSUE_TEMPLATE/bug_report.md"):
        repo["files"][path] = (clone / path).read_text()  # the maintainer pushed them
    pushed = run("acme/widgets")
    assert "Since your last check" in pushed.flat and "fixed CONTRIBUTING" in pushed.flat
    saved = json.loads((tmp_path / "state" / "repos" / "acme__widgets" / "ready.json").read_text())
    assert "drafted" not in saved


def test_after_pr_the_step_is_to_merge_it(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets", "--pr")
    data = json.loads(run("acme/widgets", "--json").output)
    step = next(s for s in data["next"] if s["kind"] == "draft")
    assert step["title"] == "merge your starter-files pull request" and "/issues/" in step["url"]


def test_no_change_since_last_check(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets")
    assert "No change since your last check" in run("acme/widgets").flat



def test_a_closed_starter_pr_stops_being_the_next_step(monkeypatch, tmp_path, fake_github):
    repo = fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets", "--pr")
    pr = next(i for i in repo["issues"] if "pull_request" in i)
    pr["state"] = "closed"  # closed without merging
    data = json.loads(run("acme/widgets", "--json").output)
    step = next(s for s in data["next"] if s["kind"] == "draft")
    assert step["title"].startswith("write the starter files")


def test_a_run_that_cant_read_the_files_keeps_the_drafted_state(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets", "--draft", str(tmp_path / "clone"))
    fake_github.fail = re.compile(r"/git/trees/")
    run("acme/widgets")
    saved = json.loads((tmp_path / "state" / "repos" / "acme__widgets" / "ready.json").read_text())
    assert "drafted" in saved
    fake_github.fail = None
    again = json.loads(run("acme/widgets", "--json").output)
    assert next(s for s in again["next"] if s["kind"] == "draft")["title"].startswith("push the")



# -- second usability test ------------------------------------------------------------------------

def test_a_reply_shows_in_the_since_line(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    item = fake_github.add_issue("acme/widgets", "Crash", "alice-dev", "NONE", created_at=ago(5))
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets")
    fake_github.add_comment("acme/widgets", item["number"], "acme", "OWNER")
    result = run("acme/widgets")
    assert f"answered or closed: @alice-dev on #{item['number']}" in result.flat
    assert "waiting past your promise: 0 (was 1)" in result.flat


def test_forgot_to_push_shows_the_command_first(monkeypatch, tmp_path, fake_github):
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    drafted = run("acme/widgets", "--draft", str(tmp_path / "clone"))
    assert "git add CONTRIBUTING.md" in drafted.flat and "isn't a git clone" in drafted.flat
    again = run("acme/widgets")
    assert "git push" in again.flat and "--draft DIR" not in again.flat
    data = json.loads(run("acme/widgets", "--json").output)
    kinds = [s["kind"] for s in data["next"]]
    assert kinds.index("draft") <= 1  # right after the license, if that's missing


def test_ready_points_to_triage_when_prs_compete(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    for who in ("amy", "ben"):
        fake_github.add_issue("acme/widgets", "fix", who, "NONE", pr=True, body="Fixes #1", created_at=ago(1))
    env(monkeypatch, tmp_path, fake_github)
    assert "2 open PRs fix #1: compare them with `uv run linus triage acme/widgets`" in run("acme/widgets").flat



# -- fifth review: the since line only reports what Linus saw ----------------------------------------

def test_an_unreadable_run_never_reports_someone_as_answered(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.add_issue("acme/widgets", "Crash", "alice-dev", "NONE", created_at=ago(5))
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets")
    fake_github.fail = re.compile(r"/issues$")
    result = run("acme/widgets")
    assert "answered or closed" not in result.flat and "(was 1)" not in result.flat


def test_a_changed_promise_is_said_not_counted_as_fixed(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    fake_github.add_issue("acme/widgets", "Crash", "alice-dev", "NONE", created_at=ago(2))
    env(monkeypatch, tmp_path, fake_github)
    run("acme/widgets", "--promise", "24h")
    result = run("acme/widgets", "--promise", "7d")
    assert "promise changed from 1 day to 7 days" in result.flat
    assert "fixed replies" not in result.flat and "(was 1)" not in result.flat


def test_the_push_command_survives_spaces_and_brackets(monkeypatch, tmp_path, fake_github):
    import shlex
    fresh_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    clone = tmp_path / "My Projects" / "[wip] widgets"
    drafted = run("acme/widgets", "--draft", str(clone))
    assert "[wip] widgets" in drafted.output.replace("\n", "")
    command = launchpad.push_command(str(clone), ["CONTRIBUTING.md"])
    assert shlex.split(command)[1] == str(clone)


def test_skipping_verify_doesnt_make_its_failure_new(monkeypatch, tmp_path, fake_github):
    healthy_repo(fake_github)
    env(monkeypatch, tmp_path, fake_github)
    calls = _verify_env(monkeypatch, "fail")
    run("acme/widgets", "--verify")
    run("acme/widgets")
    data = json.loads(run("acme/widgets", "--verify", "--json").output)
    assert "verify" not in data["since_last"]["new"] and calls
