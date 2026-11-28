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
    assert "their first issue here" in report.next[0]["detail"]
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
