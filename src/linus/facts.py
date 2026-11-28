"""`linus facts OWNER/REPO`: a dated, checkable fact sheet for grant, award and
sponsorship applications.

Programs mostly reward existing adoption and a track record, and their rules
change often, so this names no programs and estimates no money. It gathers
what applications ask for (license, age, releases, contributors, how fast
people hear back, how the project is run) with a link next to each fact so a
reviewer can check it, and the date it was read. The maintainer pastes it in.

Read-only: it reuses `ready`'s snapshot and `pulse`'s numbers, plus a few
counts (releases, contributors, merged outside PRs over a year).
"""

import re
from datetime import datetime, timedelta

from linus import launchpad, pulse
from linus.github import GitHub, GitHubError

PAGES = 5  # releases, contributors and closed PRs are counted up to 500 each


def _count(gh: GitHub, path: str, **params) -> tuple[list, bool]:
    """Up to PAGES pages of a list endpoint; True if there were more."""
    items: list = []
    for page in range(1, PAGES + 1):
        batch = gh.get(path, per_page=100, page=page, **params)
        items += batch
        if len(batch) < 100:
            return items, False
    return items, True


def gather(gh: GitHub, repo: str, *, now: datetime) -> dict:
    snap = launchpad.gather(gh, repo, now=now, authenticated=gh.authenticated)
    report = launchpad.assess(snap, now=now)
    repo = snap.repo
    info = gh.get(f"/repos/{repo}")
    facts: dict = {"repo": repo, "as_of": now.isoformat(timespec="seconds"), "url": f"https://github.com/{repo}",
                   "description": snap.description, "owner_type": snap.owner_type,
                   "created_at": info.get("created_at", ""), "license": snap.license_spdx,
                   "license_name": snap.license_name, "stars": info.get("stargazers_count"),
                   "forks": info.get("forks_count"), "unknown": dict(snap.unknown),
                   "license_path": next((p for p in sorted(snap.paths) if re.fullmatch(
                       r"(licen[cs]e|copying)([-._][^/]*)?", p, re.I)), None)}

    def safe(key, fn):
        try:
            return fn()
        except GitHubError as exc:
            facts["unknown"][key] = str(exc)[:160]
            return None

    releases = safe("releases", lambda: _count(gh, f"/repos/{repo}/releases"))
    if releases:
        listed, more = releases
        dated = sorted(r.get("published_at") or "" for r in listed if not r.get("draft"))
        facts["releases"] = {"count": len(dated), "more": more, "first": dated[0][:10] if dated else None,
                             "latest": max(listed, key=lambda r: r.get("published_at") or "").get("tag_name")
                             if listed else None, "latest_at": dated[-1][:10] if dated else None}
    contributors = safe("contributors", lambda: _count(gh, f"/repos/{repo}/contributors"))
    if contributors:
        listed, more = contributors
        facts["contributors"] = {"count": len([c for c in listed if not launchpad.is_bot(c)]), "more": more}
    year_ago = (now - timedelta(days=365)).isoformat()
    closed = safe("closed_pulls", lambda: _count(gh, f"/repos/{repo}/pulls", state="closed", sort="updated",
                                                 direction="desc"))
    if closed:
        listed, more = closed
        merged = [p for p in listed if (p.get("merged_at") or "") >= year_ago[:19]
                  and p.get("author_association") not in launchpad.MAINTAINERS and not launchpad.is_bot(p.get("user"))]
        facts["merged_outside"] = {"prs": len(merged), "people": len({(p.get("user") or {}).get("login") for p in merged}),
                                   "more": more}
    try:
        facts["pulse"] = pulse.measure(gh, repo, now=now, days=90).to_json()
    except GitHubError as exc:
        facts["unknown"]["pulse"] = str(exc)[:160]
    checks = {c.id: c for c in report.checks}
    facts["run"] = {k: {"outcome": checks[k].outcome, "how": checks[k].how}
                    for k in ("contributing", "security", "test-command", "ci", "templates", "ai-policy", "readme-install")
                    if k in checks}
    facts["coc"] = launchpad.locate(snap, launchpad.COC_RX)[1]
    facts["calls"] = gh.calls
    return facts


def _age(created: str, now: datetime) -> str:
    when = launchpad._time(created)
    if not when:
        return ""
    days = (now - when).days
    return f"{days} days" if days < 60 else f"{days // 30} months" if days < 730 else f"{days / 365:.1f} years"


def markdown(f: dict, now: datetime) -> str:
    """The fact sheet, in Markdown, each fact with where to check it."""
    url, name = f["url"], f["repo"].split("/")[-1]
    out = [f"# {name}: project facts", "",
           f"As of {f['as_of'][:10]}, read from GitHub by `linus facts {f['repo']}`. Every number links to where "
           "it can be checked; numbers marked \"at least\" hit a counting limit.", "", "## The project", ""]
    owner = "an organisation" if f["owner_type"] == "Organization" else "a personal account"
    out.append(f"- Repository: {url} (owned by {owner})")
    if f.get("description"):
        out.append(f"- What it is: {f['description']}")
    if f.get("created_at"):
        out.append(f"- Started: {f['created_at'][:10]} ({_age(f['created_at'], now)} ago)")
    lic = f.get("license")
    if lic and lic != "NOASSERTION":
        osi = " (OSI-approved)" if lic in launchpad.OSI else ""
        where = f" ({url}/blob/HEAD/{f['license_path']})" if f.get("license_path") else ""
        out.append(f"- License: {lic}{osi}{where}")
    else:
        out.append("- License: none GitHub can recognise")
    if r := f.get("releases"):
        if r["count"]:
            out.append(f"- Releases: {'at least ' if r['more'] else ''}{r['count']}, from {r['first']} to "
                       f"{r['latest_at']}; latest {r['latest']} ({url}/releases)")
        else:
            out.append(f"- Releases: none yet ({url}/releases)")
    out.append(f"- GitHub shows {f.get('stars', 0)} stars and {f.get('forks', 0)} forks "
               "(attention, not use: add downloads and known users yourself)")
    out += ["", "## People", ""]
    if c := f.get("contributors"):
        out.append(f"- Contributors with commits: {'at least ' if c['more'] else ''}{c['count']} "
                   f"({url}/graphs/contributors)")
    if m := f.get("merged_outside"):
        merged = (f"{'at least ' if m['more'] else ''}{m['prs']} from {m['people']} "
                  f"{'person' if m['people'] == 1 else 'people'}") if m["prs"] else "none"
        out.append(f"- Pull requests from outside the project merged in the last 12 months: {merged} "
                   f"({url}/pulls?q=is%3Apr+is%3Amerged)")
    if p := f.get("pulse"):
        out.append(f"- Last 90 days: {p['outside_items']} issues and PRs from {p['people']} people outside the "
                   f"project; {p['first_timers']} first-timers, {p['returning']} came back")
        if p["answered"]:
            reply = f"median {pulse.duration(p['median_hours'])}"
            if p["answered"] >= 5:
                reply += f", 9 in 10 within {pulse.duration(p['p90_hours'])}"
            out.append(f"- Time to a first maintainer reply (last 90 days): {reply}, over {p['answered']} answered; "
                       f"{len(p['waiting'])} still waiting")
    out += ["", "## How it's run", ""]
    labels = {"contributing": "Contributing guide", "test-command": "Tests", "ci": "Tests on every PR",
              "security": "Security reporting", "templates": "Issue and PR templates", "ai-policy": "AI policy",
              "readme-install": "Install instructions"}
    for key, label in labels.items():
        check = f["run"].get(key)
        if check and check["outcome"] == launchpad.PASS:
            out.append(f"- {label}: {check['how']}")
        elif check and check["outcome"] == launchpad.FAIL:
            out.append(f"- {label}: not yet")
    if f.get("coc"):
        out.append(f"- Code of conduct: {f['coc']}")
    out += ["", "## Before you apply", ""]
    if f["owner_type"] != "Organization":
        out.append("- Some fiscal hosts accept only organisation-owned repositories (Open Source Collective's "
                   "acceptance criteria, checked 2026-11). Moving a repo to an organisation keeps its history and "
                   "redirects old links.")
    out.append("- Programs change their rules often: check each one's current page. Linus doesn't estimate funding "
               "or your chances.")
    if f.get("unknown"):
        out.append("- Not read this time: " + ", ".join(sorted(f["unknown"])) + ".")
    return "\n".join(out) + "\n"
