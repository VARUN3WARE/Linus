"""Attacks through repo-controlled data: everything Linus reads from GitHub is untrusted."""

import json
import time
from datetime import datetime, timedelta, timezone

import pytest
from typer.testing import CliRunner

from linus import cli, drafts, launchpad, mdscan, policy, testcmd
from linus.source import linked_issues


def fast(fn, *args, limit=1.0):
    started = time.monotonic()
    result = fn(*args)
    assert time.monotonic() - started < limit, f"{fn.__name__} took too long"
    return result


def test_terminal_escapes_in_issue_titles_never_reach_the_terminal(monkeypatch, tmp_path, fake_github):
    fake_github.add_repo("acme/widgets")
    old = (datetime.now(timezone.utc) - timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    fake_github.add_issue("acme/widgets", "crash\x1bc\x1bM\x1b]52;c;cm0gLXJm\x07 here", "eve\x1b[2J", "NONE",
                          created_at=old)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LINUS_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setattr(cli, "_ready_client", lambda settings: fake_github.client())
    for args in (["ready", "acme/widgets", "--all"], ["pulse", "acme/widgets"], ["triage", "acme/widgets"],
                 ["facts", "acme/widgets"]):
        out = CliRunner().invoke(cli.app, args).output
        assert "\x1b" not in out and "\x07" not in out, args
    assert cli.escape("a\x1bcb[x]") == "acb\\[x]"


def test_nested_yaml_aliases_are_refused_quickly():
    levels = ["a0: &l0 [x, x, x, x, x, x, x, x, x, x]"]
    levels += [f"a{i}: &l{i} [" + ", ".join([f"*l{i - 1}"] * 10) + "]" for i in range(1, 9)]
    raw = (policy.starter(10).split("cold_start:")[0] + "\n".join(levels)
           + "\ncold_start: {unpaid_labels: [*l8]}\n").encode()
    with pytest.raises(policy.PolicyError, match="aliases"):
        fast(policy.parse, raw)
    with pytest.raises(policy.PolicyError, match="bytes"):
        policy.parse(b"#" * 70_000)


def test_crafted_text_doesnt_stall_the_regexes():
    assert fast(linked_issues, "fix" + " " * 65_530) == ()
    assert linked_issues("Fixes: #3 and closes #4") == (3, 4)
    fast(mdscan.strip_code_spans, "`" * 5_000 + "x" + "``" * 2_000)
    assert mdscan.strip_code_spans("run `pytest` then ``a ` b``") == "run  then "
    fast(launchpad.html_intro, "[![" * 3_000 + "](" * 3_000)
    fast(launchpad.strip_comments, "<!--" * 50_000)
    assert launchpad.strip_comments("a<!-- x\ny -->b") == "a\nb"
    long_readme = "# t\n\n" + "x " * 20_000 + "\n\nshort line\n"
    assert "short line" in launchpad.bounded(long_readme) and "x x x" not in launchpad.bounded(long_readme)


def test_deeply_nested_manifests_dont_crash():
    deep = "[" * 200_000
    assert testcmd.detect(["package.json"], {"package.json": deep}, {}) is None
    wf = {".github/workflows/ci.yml": deep}
    assert testcmd.detect(["x.py"], {}, wf) is None
    snap = launchpad.Snapshot(repo="a/b", paths=["package.json"], language="TypeScript", files={"package.json": deep})
    assert launchpad.user_install(snap).startswith("git clone")


def test_draft_never_writes_through_a_symlink(tmp_path):
    victim = tmp_path / "victim"
    victim.mkdir()
    clone = tmp_path / "clone"
    clone.mkdir()
    (clone / ".github").symlink_to(victim)
    rendered = {".github/pull_request_template.md": "x", "CONTRIBUTING.md": "y"}
    written, skipped = drafts.write(clone, rendered, "acme/widgets")
    assert written == ["CONTRIBUTING.md"] and ".github/pull_request_template.md" in skipped
    assert list(victim.iterdir()) == []


def test_a_committed_github_symlink_isnt_a_missing_folder():
    snap = launchpad.Snapshot(repo="a/b", paths=["main.py", ".github", "tests/test_main.py"])
    rendered = drafts.render(snap, launchpad.assess(snap, now=datetime.now(timezone.utc)))
    assert not any(path.startswith(".github/") for path in rendered)


def test_repo_commands_that_could_break_a_draft_become_todo():
    now = datetime.now(timezone.utc)
    # Only a script's name reaches the draft; a name with a newline must not.
    pkg = json.dumps({"scripts": {"test:x\n## Injected heading": "vitest"}})
    snap = launchpad.Snapshot(repo="a/b", paths=["package.json", "src/a.test.ts"], language="TypeScript",
                              files={"package.json": pkg})
    contributing = drafts.render(snap, launchpad.assess(snap, now=now))["CONTRIBUTING.md"]
    assert "Injected heading" not in contributing and "TODO(you)" in contributing
    # A CI line that would close the PR template's HTML comment.
    wf = {".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: 'pytest --> <img src=x>'\n"}
    snap = launchpad.Snapshot(repo="a/b", paths=["x.py", "tests/test_x.py", ".github/workflows/ci.yml"],
                              workflows=wf, files={})
    template = drafts.render(snap, launchpad.assess(snap, now=now))[".github/pull_request_template.md"]
    assert "-->" not in template.split("<!--", 1)[1].split("-->", 1)[0] and "<img" not in template
