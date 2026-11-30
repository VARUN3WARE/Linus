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
        batch = gh.get(path, per_page=100, page=page, **params) or []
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
                   "license_paths": [p for p in sorted(snap.paths) if re.fullmatch(
                       r"(licen[cs]e|copying)([-._][^/]*)?", p, re.I)]}

    def safe(key, fn):
        try:
            return fn()
        except GitHubError as exc:
            facts["unknown"][key] = str(exc)[:160]
            return None

    releases = safe("releases", lambda: _count(gh, f"/repos/{repo}/releases"))
    if releases is not None:
        listed, more = releases
        published = [r for r in listed if not r.get("draft") and r.get("published_at")]
        stable = [r for r in published if not r.get("prerelease")]
        latest = max(stable or published, key=lambda r: r["published_at"], default=None)
        facts["releases"] = {"count": len(published), "prereleases": len(published) - len(stable), "more": more,
                             "first": None if more else min((r["published_at"][:10] for r in published), default=None),
                             "latest": latest.get("tag_name") if latest else None,
                             "latest_at": latest["published_at"][:10] if latest else None}
    contributors = safe("contributors", lambda: _count(gh, f"/repos/{repo}/contributors"))
    if contributors is not None:
        listed, more = contributors
        facts["contributors"] = {"count": len([c for c in listed if not launchpad.is_bot(c)]), "more": more}
    year_ago = (now - timedelta(days=365)).isoformat()
    closed = safe("closed_pulls", lambda: _count(gh, f"/repos/{repo}/pulls", state="closed", sort="updated",
                                                 direction="desc"))
    if closed is not None:
        listed, more = closed
        merged = [p for p in listed if (p.get("merged_at") or "") >= year_ago[:19]
                  and p.get("author_association") not in launchpad.MAINTAINERS and not launchpad.is_bot(p.get("user"))]
        facts["merged_outside"] = {"prs": len(merged), "people": len({(p.get("user") or {}).get("login") for p in merged}),
                                   "more": more, "since": year_ago[:10]}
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
    lic, files = f.get("license"), f.get("license_paths") or []
    links = ", ".join(f"{url}/blob/HEAD/{p}" for p in files)
    if lic and lic != "NOASSERTION":
        osi = " (OSI-approved)" if lic in launchpad.OSI else ""
        out.append(f"- License: {lic}{osi}" + (f" ({links})" if links else ""))
    elif len(files) > 1:
        out.append(f"- License: several license files ({links}); GitHub doesn't name one")
    elif files:
        out.append(f"- License: a license file GitHub doesn't recognise ({links})")
    else:
        out.append("- License: none")
    if (r := f.get("releases")) is not None:
        if r["count"]:
            count = f"{'at least ' if r['more'] else ''}{r['count']}"
            if r["prereleases"]:
                count += f" ({r['prereleases']} of them prereleases)"
            span = f", the first on {r['first']}" if r.get("first") else ""
            out.append(f"- Releases: {count}{span}; latest {r['latest']} on {r['latest_at']} ({url}/releases)")
        else:
            out.append(f"- Releases: none yet ({url}/releases)")
    if f.get("stars") is not None:
        out.append(f"- GitHub shows {f['stars']} stars and {f.get('forks') or 0} forks "
                   "(attention, not use: add downloads and known users yourself)")
    out += ["", "## People", ""]
    if c := f.get("contributors"):
        out.append(f"- Contributors with commits: {'at least ' if c['more'] else ''}{c['count']} "
                   f"({url}/graphs/contributors)")
    if m := f.get("merged_outside"):
        merged = (f"{'at least ' if m['more'] else ''}{m['prs']} from {m['people']} "
                  f"{'person' if m['people'] == 1 else 'people'}") if m["prs"] else "none"
        out.append(f"- Pull requests from outside the project merged in the last 12 months: {merged} "
                   f"({url}/pulls?q=is%3Apr+is%3Amerged+merged%3A%3E%3D{m.get('since', '')}; that list also "
                   "shows maintainers' own)")
    if p := f.get("pulse"):
        least = "at least " if p.get("truncated") else ""
        out.append(f"- Last 90 days: {least}{p['outside_items']} issues and PRs from {least}{p['people']} people "
                   f"outside the project; {p['first_timers']} with no merged work here yet, {p['returning']} who "
                   "have some (as GitHub shows them today)")
        if p["answered"]:
            reply = f"median {pulse.duration(p['median_hours'])}"
            if p["answered"] >= 5:
                reply += f", 9 in 10 within {pulse.duration(p['p90_hours'])}"
            unchecked = f"; {p['unchecked']} not checked" if p.get("unchecked") else ""
            out.append(f"- Time to a first maintainer reply (last 90 days): {reply}, over {p['answered']} answered; "
                       f"{len(p['waiting'])} still waiting{unchecked}")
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
        out.append("- Some fiscal hosts (organisations that hold and pay out money for open-source projects) "
                   "accept only organisation-owned repositories. Moving a repo to an organisation keeps its history "
                   "and redirects old links.")
    out.append("- Programs change their rules often: check each one's current page. Linus doesn't estimate funding "
               "or your chances.")
    if f.get("unknown"):
        out.append("- Not read this time: " + ", ".join(sorted(f["unknown"])) + ".")
    return "\n".join(out) + "\n"
