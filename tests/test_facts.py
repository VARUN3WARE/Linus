"""`linus facts`: a dated, checkable fact sheet; names no programs, estimates no money."""

import re
from datetime import datetime, timedelta, timezone

from typer.testing import CliRunner

from linus import cli, facts

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def at(days_ago: float) -> str:
    return (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _repo(fake):
    repo = fake.add_repo("acme/widgets")
    repo |= {"description": "Terminal widgets", "license": {"spdx_id": "MIT", "name": "MIT License"},
             "stars": 42, "forks": 3, "created_at": at(180),
             "releases": [{"tag_name": "v0.2.0", "published_at": at(10)}, {"tag_name": "v0.1.0", "published_at": at(90)}],
             "contributors": [{"login": "acme", "type": "User"}, {"login": "sam", "type": "User"},
                              {"login": "dependabot[bot]", "type": "Bot"}]}
    repo["files"] |= {"pyproject.toml": '[tool.pytest.ini_options]\n', "tests/test_x.py": "", "x.py": ""}
    fake.add_issue("acme/widgets", "fix", "sam", "CONTRIBUTOR", pr=True, state="closed", merged_at=at(20),
                   created_at=at(21))
    fake.add_issue("acme/widgets", "old fix", "lee", "CONTRIBUTOR", pr=True, state="closed", merged_at=at(400),
                   created_at=at(401))
    fake.add_issue("acme/widgets", "mine", "acme", "OWNER", pr=True, state="closed", merged_at=at(5), created_at=at(6))
    return repo


def test_facts_sheet(fake_github):
    _repo(fake_github)
    data = facts.gather(fake_github.client(), "acme/widgets", now=NOW)
    sheet = facts.markdown(data, NOW)
    assert "As of 2026-11-29" in sheet and "Started: 2026-06-02 (6 months ago)" in sheet
    assert "License: MIT (OSI-approved)" in sheet and "blob/HEAD/LICENSE" not in sheet  # no LICENSE file here
    assert "Releases: 2, the first on 2026-08-31; latest v0.2.0 on 2026-11-19" in sheet
    assert "Contributors with commits: 2" in sheet
    assert "merged in the last 12 months: 1 from 1 person" in sheet
    assert "organisation-owned" in sheet  # personal account: the fiscal-host note
    assert {r.method for r in fake_github.requests} == {"GET"}


def test_facts_promise_nothing():
    """No program names to go stale, no money, no odds."""
    sheet = facts.markdown({"repo": "a/b", "url": "https://github.com/a/b", "as_of": "2026-11-29", "owner_type": "User",
                            "run": {}, "unknown": {}}, NOW)
    assert not re.search(r"(?i)\$|€|\bguarantee|\blikely to (win|get)|\bchance of\b", sheet.replace(
        "or your chances", ""))
    assert "doesn't estimate funding" in sheet


def test_facts_cli_writes_the_file(monkeypatch, tmp_path, fake_github):
    _repo(fake_github)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LINUS_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setattr(cli, "_ready_client", lambda settings: fake_github.client())

    result = CliRunner().invoke(cli.app, ["facts", "acme/widgets", "--out", str(tmp_path / "facts.md")])

    assert result.exit_code == 0, result.output
    assert (tmp_path / "facts.md").read_text().startswith("# widgets: project facts")



def test_facts_numbers_match_what_github_shows(fake_github):
    repo = _repo(fake_github)
    repo["releases"] = [{"tag_name": "v1.0.0-rc1", "published_at": at(2), "prerelease": True},
                        {"tag_name": "v0.9.0", "published_at": at(20)},
                        {"tag_name": "v1.0.0", "published_at": at(1), "draft": True}]
    repo["files"] |= {"LICENSE-MIT": "", "LICENSE-APACHE": ""}
    repo["license"] = {"spdx_id": "NOASSERTION", "name": "Other"}
    repo["stars"] = None
    data = facts.gather(fake_github.client(), "acme/widgets", now=NOW)
    sheet = facts.markdown(data, NOW)
    assert "Releases: 2 (1 of them prereleases)" in sheet and "latest v0.9.0" in sheet  # like GitHub's Latest badge
    assert "several license files" in sheet and "LICENSE-APACHE" in sheet and "LICENSE-MIT" in sheet
    assert "None stars" not in sheet and "stars" not in sheet
    assert "Open Source Collective" not in sheet


def test_facts_on_an_empty_repo(fake_github):
    import httpx
    repo = fake_github.add_repo("acme/empty")
    repo["empty"] = True
    original = fake_github._handle

    def no_content(request):
        if request.url.path.endswith("/contributors"):
            fake_github.requests.append(request)
            return httpx.Response(204)
        return original(request)

    fake_github._handle = no_content
    data = facts.gather(fake_github.client(), "acme/empty", now=NOW)
    assert data["contributors"]["count"] == 0
    assert "# empty: project facts" in facts.markdown(data, NOW)
