"""`linus pulse OWNER/REPO`: how a young project is treating the people who show up.

Over a window (default the last 30 days): how many outside issues and PRs
arrived and from how many people, how many of those people were first-timers
and how many came back, how many outside PRs were merged, and how long the
first reply from a maintainer took (owner, member or collaborator, never a
bot, never the author). Waiting times are reported as a median and as "9 in
10 answered within", over answered items only; the ones still waiting are
counted separately with their ages, never averaged away.

Read-only: GET requests only; reply lookups stop at 120 calls with a token, 40
without (GitHub allows 60 an hour without one).
"""

import math
import statistics
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta

from linus.github import GitHub, GitHubError
from linus.launchpad import FIRST_TIMERS, MAINTAINERS, _outside, _time, _trim_item, _trim_reply, ago, is_bot

PAGES = 3  # at most 300 issues and PRs from the window
MAX_CALLS = {True: 120, False: 40}  # per run, with / without a token (60 an hour is all GitHub allows without)


@dataclass
class Pulse:
    repo: str
    days: int
    since: str
    until: str
    outside_items: int = 0
    outside_issues: int = 0
    outside_prs: int = 0
    people: int = 0
    first_timers: int = 0     # people with no merged work here (as GitHub sees them now)
    returning: int = 0        # people with merged work here (as GitHub sees them now)
    merged_outside_prs: int = 0
    answered: int = 0
    median_hours: float | None = None
    p90_hours: float | None = None
    waiting: list = field(default_factory=list)   # {"number", "author", "title", "url", "age_hours"}
    closed_unanswered: int = 0                    # closed or merged with no maintainer reply
    unchecked: int = 0
    truncated: bool = False
    calls: int = 0
    rate_remaining: str | None = None
    authenticated: bool = True

    def to_json(self) -> dict:
        return asdict(self)


def percentile(values: list[float], p: float) -> float | None:
    """Nearest-rank percentile: the smallest value with at least p of the values at or below it."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p * len(ordered)) - 1)]


def first_reply_hours(item: dict, replies: list[dict]) -> float | None:
    """Hours from opening to the first maintainer reply, or None if there isn't one."""
    opened = _time(item["created_at"])
    times = []
    for r in replies:
        if r["author_association"] not in MAINTAINERS or r["author"] == item["author"]:
            continue
        if is_bot({"login": r["author"], "type": r.get("user_type", "User")}):
            continue
        if r["kind"] == "review" and r.get("state") == "PENDING":
            continue
        if (when := _time(r["created_at"])) and opened:
            times.append(max(0.0, (when - opened).total_seconds() / 3600))
    return min(times) if times else None


def measure(gh: GitHub, repo: str, *, now: datetime, days: int = 30, max_calls: int | None = None) -> Pulse:
    start = gh.calls
    since = now - timedelta(days=days)
    info = gh.get(f"/repos/{repo}")  # raises if the repo can't be opened
    repo = info["full_name"]
    budget = MAX_CALLS[gh.authenticated] if max_calls is None else max_calls
    pulse = Pulse(repo=repo, days=days, since=since.isoformat(timespec="seconds"),
                  until=now.isoformat(timespec="seconds"), authenticated=gh.authenticated)

    # `since` filters on last update, and anything opened in the window was updated in it.
    # Newest first (GitHub's default order), so paging stops once a page reaches
    # items opened before the window; older items only touched recently don't count.
    raw: list[dict] = []
    for page in range(1, PAGES + 1):
        batch = gh.get(f"/repos/{repo}/issues", state="all", since=pulse.since, per_page=100, page=page)
        raw += batch
        if len(batch) < 100 or (_time(batch[-1].get("created_at")) or now) < since:
            break
    else:
        pulse.truncated = (_time(raw[-1].get("created_at")) or now) >= since
    items, merged = [], 0
    for i in raw:
        trimmed = _trim_item(i)
        trimmed["merged_at"] = (i.get("pull_request") or {}).get("merged_at") or i.get("merged_at")
        trimmed["state"] = i.get("state", "open")
        if trimmed["is_pr"] and _outside(trimmed) and (_time(trimmed["merged_at"]) or since) > since:
            merged += 1  # merged in the window, whenever it was opened
        if (opened := _time(trimmed["created_at"])) and opened >= since:
            items.append(trimmed)
    outside = sorted((i for i in items if _outside(i)), key=lambda i: (i["created_at"], i["number"]))

    pulse.outside_items = len(outside)
    pulse.outside_prs = sum(1 for i in outside if i["is_pr"])
    pulse.outside_issues = pulse.outside_items - pulse.outside_prs
    authors: dict[str, str] = {}
    for i in outside:
        authors.setdefault(i["author"], i["author_association"])
    pulse.people = len(authors)
    pulse.first_timers = sum(1 for a in authors.values() if a in FIRST_TIMERS)
    pulse.returning = sum(1 for a in authors.values() if a == "CONTRIBUTOR")
    pulse.merged_outside_prs = merged

    waits = []
    for item in outside:
        needed = (1 if item["comments"] else 0) + (1 if item["is_pr"] else 0)
        if needed > budget - (gh.calls - start):
            pulse.unchecked += 1
            continue
        n, replies = item["number"], []
        try:
            if item["comments"]:
                replies += [_trim_reply(c, "comment")
                            for c in gh.get(f"/repos/{repo}/issues/{n}/comments", per_page=100)]
            if item["is_pr"]:
                replies += [_trim_reply(r, "review")
                            for r in gh.get(f"/repos/{repo}/pulls/{n}/reviews", per_page=100)]
        except GitHubError:
            pulse.unchecked += 1
            continue
        hours = first_reply_hours(item, replies)
        if hours is not None:
            waits.append(hours)
        elif item["state"] == "open":
            age = (now - _time(item["created_at"])).total_seconds() / 3600
            pulse.waiting.append({"number": n, "author": item["author"], "title": item["title"],
                                  "url": item["url"], "age_hours": round(age, 1)})
        else:
            pulse.closed_unanswered += 1
    pulse.answered = len(waits)
    pulse.median_hours = statistics.median(waits) if waits else None
    pulse.p90_hours = percentile(waits, 0.9)
    pulse.waiting.sort(key=lambda w: -w["age_hours"])
    pulse.calls = gh.calls - start
    pulse.rate_remaining = gh.rate_remaining
    return pulse


def duration(hours: float) -> str:
    if hours < 1:
        return f"{max(1, round(hours * 60))} min"
    if hours < 48:
        return f"{hours:.0f} hours" if hours >= 2 else f"{hours:.1f} hours"
    return f"{hours / 24:.1f} days"


def lines(p: Pulse) -> list[tuple[str, str]]:
    """(label, value) rows for the terminal, in plain words."""
    def n(count: int, word: str) -> str:
        return f"{count} {word}{'' if count == 1 else 's'}"

    rows = [("Outside issues and PRs", f"{p.outside_items} ({n(p.outside_issues, 'issue')}, {n(p.outside_prs, 'PR')}) "
                                       f"from {p.people} {'person' if p.people == 1 else 'people'}"),
            ("First-timers (no merged PR yet)", f"{p.first_timers}"),
            ("Returning (have a merged PR)", f"{p.returning}"),
            ("Outside PRs merged", f"{p.merged_outside_prs}")]
    if p.answered >= 3:
        reply = f"median {duration(p.median_hours)}"
        if p.answered >= 5:
            reply += f" · 9 in 10 within {duration(p.p90_hours)}"
        rows.append(("First maintainer reply", f"{reply} ({p.answered} answered)"))
    elif p.answered:
        # Too few for a median to mean anything: just say how long each took.
        rows.append(("First maintainer reply", f"{p.answered} answered, after {duration(p.median_hours)}"
                     + ("" if p.answered == 1 else " (median)")))
    elif not p.outside_items:
        rows.append(("First maintainer reply", "nobody has asked anything yet"))
    else:
        rows.append(("First maintainer reply", "none answered in this window"))
    if p.closed_unanswered:
        rows.append(("Closed with no reply", f"{p.closed_unanswered}"))
    if p.waiting:
        oldest = p.waiting[0]
        rows.append(("Still waiting", f"{len(p.waiting)}, oldest {ago(oldest['age_hours'])} "
                                      f"(#{oldest['number']} @{oldest['author']})"))
    else:
        rows.append(("Still waiting", "nobody"))
    if p.unchecked:
        hint = "per-run call limit; the oldest were checked first" if p.authenticated else \
            "call limit; a GITHUB_TOKEN raises it"
        rows.append(("Not checked", f"{p.unchecked} ({hint})"))
    return rows
