"""`linus pulse`: reply times and contributor counts, against the in-memory GitHub."""

import json
from datetime import datetime, timedelta, timezone

from typer.testing import CliRunner

from linus import cli, pulse

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)


def at(hours_ago: float) -> str:
    return (NOW - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_percentile_is_nearest_rank():
    assert pulse.percentile([], 0.5) is None
    assert pulse.percentile([5], 0.9) == 5
    assert pulse.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.5) == 5
    assert pulse.percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 0.9) == 9


def test_only_a_maintainer_reply_starts_the_clock():
    item = {"created_at": at(10), "author": "newdev"}
    replies = [{"kind": "comment", "author": "someone", "author_association": "NONE", "created_at": at(9)},
               {"kind": "comment", "author": "newdev", "author_association": "OWNER", "created_at": at(8)},
               {"kind": "review", "author": "acme", "author_association": "OWNER", "state": "PENDING",
                "created_at": at(7)},
               {"kind": "comment", "author": "acme", "author_association": "OWNER", "created_at": at(4)}]
    assert pulse.first_reply_hours(item, replies) == 6
    assert pulse.first_reply_hours(item, replies[:3]) is None


def _repo(fake):
    fake.add_repo("acme/widgets")
    # answered after 2h and 30h; one first-timer still waiting; a returning contributor's merged PR
    a = fake.add_issue("acme/widgets", "crash", "newdev", "NONE", created_at=at(50))
    fake.add_comment("acme/widgets", a["number"], "acme", "OWNER", created_at=at(48))
    b = fake.add_issue("acme/widgets", "docs", "sam", "CONTRIBUTOR", pr=True, state="closed",
                       merged_at=at(10), created_at=at(40))
    fake.add_review("acme/widgets", b["number"], "acme", "OWNER", submitted_at=at(10))
    fake.add_issue("acme/widgets", "question", "lee", "FIRST_TIME_CONTRIBUTOR", created_at=at(100))
    fake.add_issue("acme/widgets", "old", "old", "NONE", created_at=at(24 * 60))      # outside the window
    fake.add_issue("acme/widgets", "mine", "acme", "OWNER", created_at=at(5))         # not outside
    fake.add_issue("acme/widgets", "bump", "dependabot[bot]", "NONE", user_type="Bot", created_at=at(5))


def test_measure(fake_github):
    _repo(fake_github)
    p = pulse.measure(fake_github.client(), "acme/widgets", now=NOW, days=30)
    assert (p.outside_items, p.outside_issues, p.outside_prs, p.people) == (3, 2, 1, 3)
    assert p.first_timers == 2 and p.returning == 1 and p.merged_outside_prs == 1
    assert p.answered == 2 and p.median_hours == 16 and p.p90_hours == 30  # median of 2h and 30h
    assert [w["author"] for w in p.waiting] == ["lee"]
    assert {r.method for r in fake_github.requests} == {"GET"}


def test_pulse_cli(monkeypatch, tmp_path, fake_github):
    _repo(fake_github)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LINUS_STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setattr(cli, "_ready_client", lambda settings: fake_github.client())
    monkeypatch.setattr(cli, "datetime", type("Fixed", (datetime,), {"now": classmethod(lambda c, tz=None: NOW)}))

    out = " ".join(CliRunner().invoke(cli.app, ["pulse", "acme/widgets"]).output.split())
    assert "2 answered, after 16 hours (median)" in out and "@lee" in out and "1 PR)" in out
    data = json.loads(CliRunner().invoke(cli.app, ["pulse", "acme/widgets", "--json"]).output)
    assert data["first_timers"] == 2
    assert CliRunner().invoke(cli.app, ["pulse", "nope"]).exit_code == 2



def test_closed_without_a_reply_and_late_merges_are_counted(fake_github):
    fake_github.add_repo("acme/widgets")
    fake_github.add_issue("acme/widgets", "gave up", "x", "NONE", state="closed", created_at=at(30))
    fake_github.add_issue("acme/widgets", "old PR", "y", "CONTRIBUTOR", pr=True, state="closed",
                          merged_at=at(2), created_at=at(24 * 40))   # opened before the window, merged in it
    p = pulse.measure(fake_github.client(), "acme/widgets", now=NOW, days=30)
    assert p.closed_unanswered == 1 and p.merged_outside_prs == 1
