"""`linus ready`'s checks and next steps, as pure functions of a snapshot."""

import re
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from linus import drafts, launchpad
from linus.launchpad import FAIL, PASS, UNKNOWN, Snapshot, assess

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)

README = """# widgets

widgets is a small Python library for drawing widgets in the terminal, for people writing CLIs.

![logo](img/logo.png)

## Installation

```bash
pip install widgets
```

## Usage

```python
from widgets import box
print(box("hi"))
```

See the [guide](docs/guide.md).
"""

CONTRIBUTING = """# Contributing

## Run the tests

    pytest -q

## Using AI tools

Say so in the PR.
"""

CI = """name: ci
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install -e .[test]
      - run: pytest -q
"""

PYPROJECT = """[project]
name = "widgets"
[project.optional-dependencies]
test = ["pytest"]
[tool.pytest.ini_options]
testpaths = ["tests"]
"""


def healthy(**overrides) -> Snapshot:
    paths = ["README.md", "LICENSE", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md",
             ".github/ISSUE_TEMPLATE/bug_report.md", ".github/pull_request_template.md",
             ".github/workflows/ci.yml", "pyproject.toml", "src/widgets/__init__.py", "tests/test_widgets.py",
             "docs/guide.md", "img/logo.png"]
    snap = Snapshot(
        repo="acme/widgets", description="Terminal widgets for Python CLIs", topics=["python", "cli"],
        license_spdx="MIT", license_name="MIT License", paths=paths, readme_path="README.md",
        readme_text=README, readme_size=len(README),
        files={"CONTRIBUTING.md": CONTRIBUTING, "CODE_OF_CONDUCT.md": "# Code of conduct\nBe kind. Mail a@b.c\n",
               "SECURITY.md": "# Security\nMail sec@acme.dev\n", "pyproject.toml": PYPROJECT},
        workflows={".github/workflows/ci.yml": CI},
        release={"tag_name": "v0.2.0", "published_at": "2026-11-17T10:00:00Z"},
        items=[issue(4, "Add a border style", labels=["good first issue"], author="acme", association="OWNER",
                     body="Done when:\n- [ ] `box(style='double')` works")],
    )
    return replace(snap, **overrides)


def bare(**overrides) -> Snapshot:
    return replace(Snapshot(repo="newbie/thing", paths=["main.py"]), **overrides)


def issue(number, title="Install fails on 3.13", *, author="newdev", association="NONE", pr=False,
          labels=(), body="", created="2026-11-25T10:00:00Z", comments=0, user_type="User") -> dict:
    return {"number": number, "title": title, "url": f"https://github.com/acme/widgets/issues/{number}",
            "body": body, "author": author, "user_type": user_type, "author_association": association,
            "labels": list(labels), "comments": comments, "created_at": created, "is_pr": pr}


def reply(author, association, kind="comment", state="", user_type="User") -> dict:
    return {"kind": kind, "author": author, "user_type": user_type, "author_association": association,
            "state": state, "created_at": "2026-11-26T10:00:00Z"}


def outcomes(report) -> dict:
    return {c.id: c.outcome for c in report.checks}


def test_bare_repo_starts_with_the_license_then_the_readme():
    report = assess(bare(), now=NOW)
    got = outcomes(report)
    assert got["license"] == got["readme"] == got["description"] == FAIL
    for check_id in ("readme-intro", "readme-install", "readme-usage", "readme-links", "readme-size"):
        assert got[check_id] == UNKNOWN
    assert [s["id"] for s in report.next[:3]] == ["license", "readme", "description"]


def test_healthy_repo_has_nothing_to_fix():
    report = assess(healthy(), now=NOW)
    assert [c for c in report.checks if c.outcome == FAIL] == []
    assert report.next == [] and report.outside_merged == 0
    assert report.check("contributing").how == "CONTRIBUTING.md shows how to run `pytest`"
    assert report.check("ci").how == "ci.yml runs `pytest -q`"


@pytest.mark.parametrize("spdx, outcome, words", [
    ("NOASSERTION", FAIL, "can't recognise"),
    ("CC0-1.0", UNKNOWN, "OSI list"),
    ("GPL-3.0", PASS, "OSI-approved"),
    (None, FAIL, "no license"),
])
def test_license(spdx, outcome, words):
    check = assess(healthy(license_spdx=spdx), now=NOW).check("license")
    assert check.outcome == outcome and words in check.how


def test_only_a_maintainer_reply_counts():
    def waiting(replies, pr=False):
        snap = healthy(items=[issue(12, pr=pr, comments=1)], replies={"12": replies})
        return [w["number"] for w in assess(snap, now=NOW).waiting]

    assert waiting([reply("someone", "NONE")]) == [12]                 # a stranger's "+1"
    assert waiting([reply("helper", "COLLABORATOR")]) == []
    assert waiting([reply("acme", "OWNER", kind="review", state="COMMENTED")], pr=True) == []
    assert waiting([reply("acme", "OWNER", kind="review", state="PENDING")], pr=True) == [12]
    assert waiting([reply("ci-bot[bot]", "MEMBER", user_type="Bot")]) == [12]
    assert waiting([reply("newdev", "OWNER")]) == [12]                 # the author's own comment


def test_bots_and_maintainers_are_never_waiting():
    snap = healthy(items=[issue(1, author="dependabot[bot]", user_type="Bot"), issue(2, association="MEMBER")],
                   replies={"1": [], "2": []})
    assert assess(snap, now=NOW).waiting == []


def test_an_overdue_person_comes_before_a_missing_license():
    snap = healthy(license_spdx=None, items=[issue(12, created="2026-11-25T10:00:00Z")], replies={"12": []})
    report = assess(snap, now=NOW)
    assert report.next[0]["kind"] == "person" and report.next[0]["id"] == "waiting:12"
    assert "no merged work here yet" in report.next[0]["detail"]  # NONE: maybe not their first issue
    assert report.next[1]["id"] == "license"
    assert report.check("waiting").outcome == FAIL


def test_within_the_promise_is_waiting_but_not_a_next_step():
    snap = healthy(items=healthy().items + [issue(12, created="2026-11-28T12:00:00Z")], replies={"12": []})
    report = assess(snap, now=NOW)
    assert [w["number"] for w in report.waiting] == [12] and not report.waiting[0]["overdue"]
    assert report.next == [] and report.check("waiting").outcome == PASS
    assert "within your promise" in report.check("waiting").how


def test_a_shorter_promise_makes_it_overdue():
    snap = healthy(items=[issue(12, created="2026-11-28T12:00:00Z")], replies={"12": []})
    assert assess(snap, now=NOW, promise_hours=12).next[0]["id"] == "waiting:12"


def test_unchecked_items_make_waiting_unknown_not_a_pass():
    snap = healthy(items=[issue(12, comments=3)], unchecked=[12], authenticated=False)
    check = assess(snap, now=NOW).check("waiting")
    assert check.outcome == UNKNOWN and "1 more not checked" in check.how and "GITHUB_TOKEN" in check.how


def test_old_items_are_not_waiting():
    snap = healthy(items=[issue(12, created="2026-07-01T10:00:00Z")], replies={})
    assert assess(snap, now=NOW).waiting == []


def test_good_first_issues():
    paid = healthy(items=[issue(12, labels=["good first issue", "bounty"], body="- [ ] do it")])
    check = assess(paid, now=NOW).check("bounty-on-gfi")
    assert check.outcome == FAIL and "#12" in check.how

    custom = healthy(items=[issue(12, labels=["Good First Issue", "paid"], body="- [ ] do it")])
    assert assess(custom, now=NOW, bounty_labels=("bounty", "paid")).check("bounty-on-gfi").outcome == FAIL

    vague = healthy(items=[issue(9, labels=["good-first-issue"], body="pls fix")])
    check = assess(vague, now=NOW).check("good-first-issues")
    assert check.outcome == FAIL and "#9" in check.how

    clear = healthy(items=[issue(9, labels=["good first issue"], body="- [ ] add a test")])
    assert assess(clear, now=NOW).check("good-first-issues").outcome == PASS

    none = healthy(items=[])
    assert assess(none, now=NOW).check("good-first-issues").outcome == FAIL


def test_contributing_must_show_the_test_command():
    snap = healthy(files={**healthy().files, "CONTRIBUTING.md": "# Contributing\n\nSend a PR!\n"})
    check = assess(snap, now=NOW).check("contributing")
    assert check.outcome == FAIL and "`pytest -q`" in check.how
    snap = healthy(files={**healthy().files, "CONTRIBUTING.md": "Run:\n\n```\npytest\n```\n"})
    assert assess(snap, now=NOW).check("contributing").outcome == PASS


def test_placeholders_are_found_with_file_and_line():
    coc = "# Code of conduct\n" + "line\n" * 50 + "Report to [INSERT CONTACT METHOD].\n"
    snap = healthy(files={**healthy().files, "CODE_OF_CONDUCT.md": coc})
    check = assess(snap, now=NOW).check("placeholders")
    assert check.outcome == FAIL and "CODE_OF_CONDUCT.md:52 still says [INSERT CONTACT METHOD]" in check.how


def test_security():
    no_file = [p for p in healthy().paths if p != "SECURITY.md"]
    assert assess(healthy(paths=no_file, pvr=None), now=NOW).check("security").outcome == UNKNOWN
    assert assess(healthy(paths=no_file, pvr=True), now=NOW).check("security").outcome == PASS
    assert assess(healthy(paths=no_file, pvr=False), now=NOW).check("security").outcome == FAIL


def test_missing_data_is_unknown_never_a_failure():
    snap = healthy(release=None, items=[], unknown={"releases": "GitHub's rate limit was reached",
                                                     "issues": "GitHub's rate limit was reached"})
    got = outcomes(assess(snap, now=NOW))
    assert got["release"] == got["waiting"] == got["good-first-issues"] == got["bounty-on-gfi"] == UNKNOWN
    assert FAIL not in got.values()

    no_tree = assess(healthy(unknown={"tree": "needs more access to see"}), now=NOW)
    assert FAIL not in outcomes(no_tree).values()


def test_readme_checks():
    snap = healthy(readme_text="# widgets\n\nTiny.\n\n[broken](docs/nope.md)\n")
    got = assess(snap, now=NOW)
    assert got.check("readme-intro").outcome == FAIL
    assert got.check("readme-install").outcome == FAIL and "pip install widgets" in got.check("readme-install").fix
    assert got.check("readme-links").outcome == FAIL and "docs/nope.md" in got.check("readme-links").how
    assert assess(healthy(readme_size=600_000), now=NOW).check("readme-size").outcome == FAIL
    rst = assess(healthy(readme_path="README.rst", readme_text="widgets\n=======\n"), now=NOW)
    assert rst.check("readme-intro").outcome == UNKNOWN


def test_ci_unknown_when_some_workflows_were_not_read():
    paths = healthy().paths + [".github/workflows/lint.yml", ".github/workflows/docs.yml"]
    snap = healthy(paths=paths, workflows={".github/workflows/lint.yml": "jobs: {}"})
    check = assess(snap, now=NOW).check("ci")
    assert check.outcome == UNKNOWN and "not read" in check.how


def test_every_check_has_a_rank_and_steps_are_deterministic():
    report = assess(bare(), now=NOW)
    for c in report.checks:
        assert c.id in launchpad.RANK or c.id in ("license", "verify", "waiting")
        assert c.outcome != FAIL or c.fix, c.id
        assert c.gate in launchpad.GATES
    assert assess(bare(), now=NOW).next == report.next


def test_a_question_mark_is_never_a_next_step():
    report = assess(bare(), now=NOW)
    unknown = {c.id for c in report.checks if c.outcome == UNKNOWN}
    assert unknown and not unknown & {s["id"] for s in report.next}


def test_outside_merged_prs_count_for_the_bridge():
    snap = healthy(closed_pulls=[
        {"number": 1, "merged_at": "2026-11-01T00:00:00Z", "author": "newdev", "user_type": "User",
         "author_association": "CONTRIBUTOR"},
        {"number": 2, "merged_at": "2026-11-01T00:00:00Z", "author": "acme", "user_type": "User",
         "author_association": "OWNER"},
        {"number": 3, "merged_at": None, "author": "x", "user_type": "User", "author_association": "NONE"},
        {"number": 4, "merged_at": "2026-11-01T00:00:00Z", "author": "renovate[bot]", "user_type": "Bot",
         "author_association": "NONE"},
    ])
    assert assess(snap, now=NOW).outside_merged == 1


def test_promise_parsing():
    assert launchpad.parse_promise("72h") == 72 and launchpad.parse_promise(" 3D ") == 72
    for bad in ("9x", "0h", "31d", "", "3 days"):
        with pytest.raises(ValueError):
            launchpad.parse_promise(bad)
    assert launchpad.promise_text(72) == "3 days" and launchpad.promise_text(1) == "1 hour"


def test_report_round_trips_through_json(tmp_path):
    report = assess(healthy(), now=NOW)
    launchpad.save(tmp_path, report)
    saved = launchpad.load(tmp_path, "acme/widgets")
    again = launchpad.report_from_json(saved["report"])
    assert again.checks == report.checks and saved["promise_hours"] == 72
    assert launchpad.status_lines(tmp_path) == ["acme/widgets · as of 2026-11-29: nothing to fix; nobody waiting"]


def test_status_line_names_people_waiting_and_the_next_fix(tmp_path):
    snap = healthy(license_spdx=None, items=[issue(12)], replies={"12": []})
    launchpad.save(tmp_path, assess(snap, now=NOW))
    assert launchpad.status_lines(tmp_path) == [
        "acme/widgets · as of 2026-11-29: 1 person waiting past your 3 days promise; next: add a license"]


# Launchpad never sells popularity: no stars, no hype, no made-up percentages.
HYPE = re.compile(r"(?i)\b(stars?|viral|trending|guarantee[sd]?|popular(ity)?)\b|\d+(\.\d+)?\s?%")


def test_copy_is_honest():
    texts = [why for why, _ in launchpad.WHY.values()] + list(drafts.TEMPLATES.values())
    for snap in (healthy(), bare(), healthy(license_spdx=None, items=[issue(3, labels=["good first issue"])])):
        report = assess(snap, now=NOW)
        texts += [c.fix for c in report.checks] + [c.how for c in report.checks]
        texts += [s["title"] + s["detail"] for s in report.next]
    for text in texts:
        assert not HYPE.search(text), text


def test_account_default_files_from_owner_dot_github_count():
    own = [p for p in healthy().paths if p not in ("CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md",
                                                     ".github/ISSUE_TEMPLATE/bug_report.md",
                                                     ".github/pull_request_template.md")]
    files = {k: v for k, v in healthy().files.items() if k == "pyproject.toml"}
    files["@acme/.github/CONTRIBUTING.md"] = "# Contributing\n\nEvery repo: `make check`.\n"
    snap = healthy(paths=own, files=files, defaults_repo="acme/.github",
                   default_paths=["CONTRIBUTING.md", "SECURITY.md", ".github/ISSUE_TEMPLATE/bug.yml",
                                  ".github/pull_request_template.md"])
    report = assess(snap, now=NOW)
    contributing = report.check("contributing")
    assert contributing.outcome == PASS and "from acme/.github" in contributing.how
    assert report.check("security").outcome == PASS and "from acme/.github" in report.check("security").how
    assert report.check("templates").outcome == PASS
    assert set(drafts.render(snap, report)) == set()  # nothing to draft: the account defaults cover it


def test_unreadable_account_defaults_are_unknown_not_missing():
    own = [p for p in healthy().paths if p not in ("CONTRIBUTING.md", ".github/pull_request_template.md")]
    snap = healthy(paths=own, unknown={"defaults": "GitHub error 502"})
    report = assess(snap, now=NOW)
    assert report.check("contributing").outcome == UNKNOWN
    assert report.check("templates").outcome == UNKNOWN


def test_long_titles_are_cut_at_a_word():
    assert launchpad.shorten("fix: correct edge cases in chunk, slugify, parse_duration, wrap", 60) == \
        "fix: correct edge cases in chunk, slugify, parse_duration…"
    assert launchpad.shorten("short", 60) == "short"


# Regressions from dogfooding on well-run repos (none of these may be a ✗).

def test_indented_install_block_and_logo_title_count():
    readme = ('<p align="center"><img src="img/logo.png" alt="widgets"></p>\n\n'
              "widgets is a small Python library for drawing widgets in the terminal, for CLI authors.\n\n"
              "## Installation\n\n    pip install widgets\n\nThen:\n\n    >>> import widgets\n")
    report = assess(healthy(readme_text=readme), now=NOW)
    assert report.check("readme-intro").outcome == PASS and "image or HTML" in report.check("readme-intro").how
    assert report.check("readme-install").outcome == PASS
    assert report.check("readme-usage").outcome == PASS


def test_example_before_any_usage_heading_counts():
    readme = ("# widgets\n\nwidgets is a small Python library for drawing widgets in the terminal, for you.\n\n"
              "```pycon\n>>> import widgets\n>>> widgets.box('hi')\n```\n\n## Installation\n\n"
              "```shell\n$ pip install widgets\n```\n")
    report = assess(healthy(readme_text=readme), now=NOW)
    assert report.check("readme-usage").outcome == PASS and "import widgets" in report.check("readme-usage").how
    only_install = readme.split("```pycon")[0] + "## Get it\n\n```\npip install widgets\n```\n"
    report = assess(healthy(readme_text=only_install), now=NOW)
    assert report.check("readme-install").outcome == PASS
    assert report.check("readme-usage").outcome == FAIL


def test_links_inside_html_comments_are_ignored():
    readme = README + '\n<!-- [[[cog\nfor s in sponsors: print(f"[x](docs/_static/{s[\'img\']})")\n]]] -->\n'
    assert assess(healthy(readme_text=readme), now=NOW).check("readme-links").outcome == PASS


def test_dual_licensing_is_unknown_not_missing():
    paths = [p for p in healthy().paths if p != "LICENSE"] + ["LICENSE-APACHE", "LICENSE-MIT"]
    check = assess(healthy(license_spdx="NOASSERTION", paths=paths), now=NOW).check("license")
    assert check.outcome == UNKNOWN and "dual" in check.how


def test_ci_with_unrecognised_test_scripts_is_unknown():
    snap = healthy(workflows={".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: scripts/test\n"})
    check = assess(snap, now=NOW).check("ci")
    assert check.outcome == UNKNOWN and "recognises" in check.how
    no_workflows = [p for p in healthy().paths if not p.startswith(".github/workflows/")]
    assert assess(healthy(paths=no_workflows, workflows={}), now=NOW).check("ci").outcome == FAIL


def test_contributing_with_its_own_test_script_counts():
    files = {**healthy().files, "CONTRIBUTING.md": "# Contributing\n\nRun the checks:\n\n```shell\n$ scripts/test\n```\n"}
    assert assess(healthy(files=files), now=NOW).check("contributing").outcome == PASS


# Regressions from the code review.

def test_repeated_headings_and_big_readmes_stay_fast_and_right():
    readme = README.replace("## Installation", "### Installation\n\nSee below.\n\n### Installation")
    assert assess(healthy(readme_text=readme), now=NOW).check("readme-install").outcome == PASS
    import time
    huge = "# x\n\nx is a library that does a thing for people who need the thing.\n\n" + "## Example\n\nno.\n\n" * 3000
    started = time.monotonic()
    assess(healthy(readme_text=huge), now=NOW)
    assert time.monotonic() - started < 3


def test_a_readme_too_big_to_read_is_unknown():
    snap = healthy(readme_text="", readme_size=2_000_000,
                   unknown={"readme_text": "GitHub doesn't return the text of a README over 1 MB"})
    got = outcomes(assess(snap, now=NOW))
    assert [got[k] for k in ("readme-intro", "readme-install", "readme-usage", "readme-links")] == [UNKNOWN] * 4
    assert got["readme-size"] == FAIL


def test_links_to_githubs_own_pages_are_not_broken():
    readme = README + "\n[issues](../../issues) ![ci](../../actions/workflows/ci.yml/badge.svg)\n"
    assert assess(healthy(readme_text=readme), now=NOW).check("readme-links").outcome == PASS


def test_unread_pyproject_makes_the_test_command_unknown():
    paths = [p for p in healthy().paths if not p.startswith("tests/") and not p.startswith(".github/workflows")]
    snap = healthy(paths=paths, workflows={}, files={}, unknown={"file:pyproject.toml": "GitHub error 502"})
    assert assess(snap, now=NOW).check("test-command").outcome == UNKNOWN


def test_non_python_and_unrecognised_tests_are_not_failures():
    c_repo = bare(language="C", paths=["CMakeLists.txt", "src/main.c", "docs/conf.py"])
    assert assess(c_repo, now=NOW).check("test-command").outcome == UNKNOWN
    js = bare(language="JavaScript", paths=["package.json", "src/index.js", "docs/conf.py"])
    check = assess(js, now=NOW).check("test-command")
    assert check.outcome == FAIL and "vitest" in check.fix
    django = bare(language="Python", paths=["manage.py", "app/tests.py", "app/models.py"])
    check = assess(django, now=NOW).check("test-command")
    assert check.outcome == UNKNOWN and "app/tests.py" in check.how
    assert assess(bare(language="Python"), now=NOW).check("test-command").outcome == FAIL


def test_over_a_hundred_recent_open_items_make_waiting_unknown():
    items = [issue(n, author="acme", association="OWNER", created="2026-11-20T10:00:00Z") for n in range(100)]
    check = assess(healthy(items=items, items_truncated=True), now=NOW).check("waiting")
    assert check.outcome == UNKNOWN and "newest 100" in check.how


def test_org_repo_without_a_token_says_private_members_may_be_missed():
    snap = healthy(owner_type="Organization", authenticated=False, items=healthy().items + [issue(12)],
                   replies={"12": []})
    assert any("private" in n for n in assess(snap, now=NOW).notes)


def test_cold_start_rules_make_a_bounty_on_a_good_first_issue_safe():
    snap = healthy(items=[issue(12, labels=["good first issue", "bounty"], body="- [ ] do it")])
    check = assess(snap, now=NOW, unpaid_labels=("good first issue",)).check("bounty-on-gfi")
    assert check.outcome == PASS and "cold_start" in check.how



def test_a_typescript_repo_is_checked_in_its_own_terms():
    pkg = '{"name": "@acme/widgets", "scripts": {"test": "vitest run"}}'
    ci = "jobs:\n  t:\n    steps:\n      - run: npm ci\n      - run: npm test\n"
    paths = ["package.json", "package-lock.json", "src/index.ts", "src/index.test.ts", ".github/workflows/ci.yml",
             "README.md", "LICENSE"]
    snap = healthy(language="TypeScript", paths=paths, files={"package.json": pkg},
                   workflows={".github/workflows/ci.yml": ci}, readme_text="# widgets\n\nShort.\n")
    report = assess(snap, now=NOW)
    assert report.check("test-command").how == "`npm test` (from .github/workflows/ci.yml)"
    assert report.check("ci").outcome == PASS
    assert "npm install @acme/widgets" in report.check("readme-install").fix
    rendered = drafts.render(snap, report)
    assert "    npm ci" in rendered["CONTRIBUTING.md"] and "    npm test" in rendered["CONTRIBUTING.md"]
    assert "- Node version:" in rendered[".github/ISSUE_TEMPLATE/bug_report.md"]
    assert ".github/workflows/tests.yml" not in rendered  # the workflow draft is pytest-only


# Regressions from dogfooding JS/TS, Rust and Go repos.

def test_short_taglines_and_html_pitches_count_as_an_opening():
    chalk = ('<h1 align="center">\n\t<img width="320" src="media/logo.svg" alt="Chalk">\n</h1>\n\n'
             "> Terminal string styling done right\n\n## Install\n\n```sh\nnpm install chalk\n```\n")
    zod = ('<p align="center">\n  <img src="logo.svg" alt="Zod logo" />\n  <h1 align="center">Zod</h1>\n'
           '  <p align="center">\n    TypeScript-first schema validation with static type inference\n    <br/>\n'
           "  </p>\n</p>\n\n## Installation\n")
    for readme in (chalk, zod):
        assert assess(healthy(readme_text=readme), now=NOW).check("readme-intro").outcome == PASS


def test_rust_and_go_install_snippets_count():
    serde = ("# serde\n\nSerde is a framework for serializing Rust data structures.\n\n"
             "```toml\n[dependencies]\nserde = \"1.0\"\n```\n")
    rust = healthy(readme_text=serde, paths=["Cargo.toml", "src/lib.rs", "README.md"], language="Rust")
    assert assess(rust, now=NOW).check("readme-install").outcome == PASS
    tea = ("# Bubble Tea\n\nThe fun, functional and stateful way to build terminal apps.\n\n## Tutorial\n\n"
           "```go\nimport tea \"charm.land/bubbletea/v2\"\n```\n")
    go = healthy(repo="charmbracelet/bubbletea", readme_text=tea, paths=["go.mod", "tea.go", "README.md"],
                 language="Go")
    assert assess(go, now=NOW).check("readme-install").outcome == PASS


def test_system_package_installs_are_not_usage_examples():
    readme = ("# rg\n\nripgrep searches your files for a pattern, quickly and recursively.\n\n## Installation\n\n"
              "```\n$ sudo port install ripgrep\n```\n")
    report = assess(healthy(readme_text=readme), now=NOW)
    assert report.check("readme-install").outcome == PASS
    assert report.check("readme-usage").outcome == FAIL


# Regressions from the third review: Python repos stay Python; installs name the right thing.

def test_a_python_app_with_a_react_frontend_keeps_python_checks_and_drafts():
    paths = ["pyproject.toml", "package.json", "app/views.py", "tests/test_views.py", "frontend/src/App.tsx"]
    snap = healthy(language="TypeScript", paths=paths, workflows={}, files={
        "pyproject.toml": PYPROJECT, "package.json": '{"name": "frontend", "private": true, "scripts": {"test": "jest"}}'})
    report = assess(snap, now=NOW)
    assert report.check("test-command").how == "`pytest` (from pyproject.toml)"
    rendered = drafts.render(snap, report)
    assert "- run: pip install" in rendered[".github/workflows/tests.yml"]
    assert "npm" not in rendered[".github/workflows/tests.yml"]


def test_install_suggestions_name_the_right_thing():
    def install(**kw):
        return launchpad.user_install(healthy(**kw))
    private = {"package.json": '{"name": "web", "private": true}'}
    assert install(language="TypeScript", paths=["package.json"], files=private) == \
        "git clone https://github.com/acme/widgets.git"
    crate = {"Cargo.toml": '[package]\nname = "widget-cli"\n'}
    assert install(language="Rust", paths=["Cargo.toml", "src/main.rs"], files=crate) == "cargo install widget-cli"
    assert install(language="Rust", paths=["Cargo.toml", "src/lib.rs"], files=crate) == "cargo add widget-cli"
    gomod = {"go.mod": "module example.com/widgets/v2\n\ngo 1.22\n"}
    assert install(language="Go", paths=["go.mod", "w.go"], files=gomod) == "go get example.com/widgets/v2"


def test_more_test_layouts_are_not_no_tests():
    for paths in (["rust/Cargo.toml", "rust/src/lib.rs"], ["package.json", "src/a.test.mjs"],
                  ["package.json", "cypress/e2e/home.cy.ts"], ["deno.json", "mod_test.ts"]):
        snap = bare(language="TypeScript" if "package.json" in paths or "deno.json" in paths else "Rust", paths=paths)
        assert assess(snap, now=NOW).check("test-command").outcome == UNKNOWN, paths


def test_unreleased_work_gets_a_nudge_never_a_failure():
    snap = healthy(commits_since_release=25)  # healthy(): v0.2.0 released 12 days before NOW
    report = assess(snap, now=NOW)
    assert report.check("release").outcome == PASS and "25 commits since" in report.check("release").how
    assert not any("release would" in n for n in report.notes)  # 12 days: too soon to nudge
    later = assess(snap, now=NOW.replace(month=12, day=28))
    assert any("25 commits since v0.2.0" in n for n in later.notes)


def test_a_fresh_github_readme_gets_a_fix_that_builds_on_its_title():
    check = assess(healthy(readme_text="# widgets\n"), now=NOW).check("readme-intro")
    assert check.outcome == FAIL and check.fix.startswith("Under `# widgets`, add:")


def test_the_ci_fix_fits_the_ecosystem():
    ts = bare(language="TypeScript", paths=["package.json", "src/a.ts"])
    fix = assess(ts, now=NOW).check("ci").fix
    assert "Node.js" in fix and "tests.yml" not in fix


# Round 2: day 0, from zero issues to a first good first issue.

def test_no_issues_yet_gets_a_prefilled_good_first_issue_link():
    from urllib.parse import parse_qs, urlparse
    report = assess(healthy(items=[]), now=NOW)
    check = report.check("good-first-issues")
    assert check.outcome == FAIL and check.how == "no open issues"
    url = urlparse(check.url)
    assert url.path == "/acme/widgets/issues/new"
    query = parse_qs(url.query)
    assert query["labels"] == ["good first issue"]
    body = query["body"][0]
    assert launchpad.DONE.search(body) and "`pytest -q`" in body and "@acme" in body and len(body) < 1500
    step = next(s for s in report.next if s["id"] == "good-first-issues")
    assert step["url"] == check.url


def test_unlabelled_issues_are_named_newest_first():
    items = [issue(2, created="2026-11-01T00:00:00Z"), issue(7, created="2026-11-20T00:00:00Z"),
             issue(4, created="2026-11-10T00:00:00Z")]
    check = assess(healthy(items=items, replies={"2": [], "4": [], "7": []}), now=NOW).check("good-first-issues")
    assert check.how == "none labelled; newest open issues: #7, #4, #2"
    assert check.url == "https://github.com/acme/widgets/issues"


def test_drafts_include_a_good_first_issue_template():
    snap = bare(paths=["main.py", "tests/test_main.py"])
    rendered = drafts.render(snap, assess(snap, now=NOW))
    template = rendered[".github/ISSUE_TEMPLATE/good_first_issue.md"]
    assert "labels: good first issue" in template and "## Done when" in template
    assert "Comment on the issue before you start" in rendered["CONTRIBUTING.md"]


def test_compare_reports_fixed_and_new():
    before = assess(bare(), now=NOW)
    saved = {"checked_at": "2026-11-28T10:00:00+00:00", "report": before.to_json()}
    after = assess(bare(description="Terminal widgets", license_spdx="MIT"), now=NOW)
    since = launchpad.compare(saved, after)
    assert set(since["fixed"]) == {"description", "license"} and since["new"] == []
    assert launchpad.since_line(since, after).startswith("Since your last check (2026-11-28 10:00 UTC): fixed")
    assert launchpad.compare(None, after) is None



def test_a_verify_result_counts_and_keeps_the_repo_in_the_bundle():
    report = assess(bare(), now=NOW)
    launchpad.apply_verify(report, {"outcome": FAIL, "how": "2 failed"})
    assert report.gates()["run"]["fail"] == 4  # test-command, ci, release, and now verify
    step = next(s for s in report.next if s["kind"] == "draft")
    assert "newbie/thing" in step["fix"] and "OWNER/REPO" not in step["fix"]


# Audit of the young repos (49 ✗ checked by hand, 2 false): AI policies in prose count.

def test_an_ai_policy_written_as_a_sentence_counts():
    for text in ("## Pull requests\n\nIf you used an AI assistant, say so and confirm you reviewed every line.\n",
                 "### Agent attribution\n\nEvery agent-written PR carries an attribution block.\n"):
        files = {**healthy().files, "CONTRIBUTING.md": CONTRIBUTING.split("## Using AI tools")[0] + text}
        assert assess(healthy(files=files), now=NOW).check("ai-policy").outcome == PASS, text
    product = {**healthy().files, "CONTRIBUTING.md": "# Contributing\n\nOur agent runs `pytest -q`.\n"}
    assert assess(healthy(files=product), now=NOW).check("ai-policy").outcome == FAIL  # "agent" alone isn't a policy


def test_install_fixes_say_what_they_assume():
    prose = README.replace("```bash\npip install widgets\n```", "Install it from PyPI.")
    check = assess(healthy(readme_text=prose), now=NOW).check("readme-install")
    assert check.how == '"## Installation" has no code block'
    assert "once it's published on PyPI" in check.fix and "git+https://github.com/acme/widgets.git" in check.fix
    hacs = assess(healthy(readme_text=prose, paths=healthy().paths + ["hacs.json"]), now=NOW).check("readme-install")
    assert "HACS" in hacs.fix and "pip install" not in hacs.fix


def test_contributing_that_promises_private_reporting_while_it_is_off():
    files = {**healthy().files, "CONTRIBUTING.md": CONTRIBUTING + "\nReport security issues privately through the Security tab.\n"}
    paths = [p for p in healthy().paths if p != "SECURITY.md"]
    check = assess(healthy(files=files, paths=paths, pvr=False), now=NOW).check("security")
    assert check.outcome == FAIL and "sends people to private reporting, but it's turned off" in check.how
