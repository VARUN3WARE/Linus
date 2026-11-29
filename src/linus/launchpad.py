"""Launchpad: `linus ready OWNER/REPO`, the front door for a first-time maintainer.

It walks the path a stranger takes through a repo (find it, be allowed to use
it, run it, contribute to it, get an answer) and grades nothing. Every check is
✓ (with how Linus knows), ✗ (with one concrete fix) or ? (with why Linus
couldn't tell); a ? is never counted or shown as a failure. The output leads
with one next step, and people waiting on a reply always come first.

Two halves, so the logic is testable without a network:
- `gather` does all the I/O, GET requests only, into a JSON-able `Snapshot`.
- `assess` and `next_steps` are pure functions of a snapshot.

Why these checks: docs/launchpad/ holds the research, the judge's audit, the
debate and the decision this follows.
"""

import base64
import json
import posixpath
import re
import tomllib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from linus import mdscan, testcmd
from linus.source import linked_issues
from linus.github import GitHub, GitHubError

PASS, FAIL, UNKNOWN = "pass", "fail", "unknown"
MARK = {PASS: "✓", FAIL: "✗", UNKNOWN: "?"}
GATES = {"find": "Find it", "use": "Allowed to use it", "run": "Can run it",
         "contribute": "Can contribute", "answer": "Gets an answer"}

DEFAULT_PROMISE_H = 72
WINDOW_DAYS = 90  # only issues and PRs opened this recently count as someone waiting
MAINTAINERS = {"OWNER", "MEMBER", "COLLABORATOR"}
FIRST_TIMERS = {"FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR", "NONE"}
GFI_LABELS = {"good first issue", "good-first-issue"}
README_LIMIT = 512_000  # GitHub stops rendering a README above 500 KiB
MAX_CALLS = {True: 35, False: 25}  # per run, with / without a token; reply lookups get what's left

# OSI-approved SPDX ids, checked 2026-11; unknown ids are ?, never ✗.
OSI = frozenset({
    "MIT", "MIT-0", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "0BSD", "ISC", "MPL-2.0",
    "GPL-2.0", "GPL-2.0-only", "GPL-2.0-or-later", "GPL-3.0", "GPL-3.0-only", "GPL-3.0-or-later",
    "LGPL-2.1", "LGPL-2.1-only", "LGPL-2.1-or-later", "LGPL-3.0", "LGPL-3.0-only", "LGPL-3.0-or-later",
    "AGPL-3.0", "AGPL-3.0-only", "AGPL-3.0-or-later", "EPL-2.0", "EUPL-1.2", "BSL-1.0", "Zlib",
    "Unlicense", "Artistic-2.0", "UPL-1.0", "OSL-3.0", "ECL-2.0", "MS-PL", "MS-RL", "PostgreSQL",
    "NCSA", "CDDL-1.0",
})

# The order ✗ findings become next steps in, after overdue people and the license.
RANK = ("readme", "readme-intro", "readme-install", "readme-usage", "description", "topics", "test-command",
        "contributing", "bounty-on-gfi", "templates", "ai-policy", "security", "placeholders", "readme-links",
        "ci", "release", "good-first-issues", "readme-size")

# Why each check matters, with how solid that is: [fact] is how GitHub or the
# law works, [studies] is published research, [convention] is common practice.
WHY = {
    "description": ("GitHub's repository search matches the name, description and topics.", "fact"),
    "topics": ("GitHub's repository search matches the name, description and topics.", "fact"),
    "readme": ("The README is the first thing a visitor sees on the repo page.", "convention"),
    "readme-intro": ("Studies of GitHub READMEs link a clear opening (what it is, who it's for) to more use.",
                     "studies"),
    "readme-install": ("People decide in minutes whether they can try a project; an install block removes the "
                       "first barrier.", "studies"),
    "readme-usage": ("A runnable example shows what the project does faster than prose.", "studies"),
    "readme-links": ("Broken images and links make a project look abandoned.", "convention"),
    "readme-size": ("GitHub stops rendering READMEs over 500 KiB.", "fact"),
    "license": ("Without a license, default copyright applies: nobody may legally use, copy or change the code.",
                "fact"),
    "test-command": ("A contributor needs one command that shows their change didn't break anything.",
                     "convention"),
    "ci": ("Automatic checks on every PR show newcomers their change is tested, and speed up your review.",
           "convention"),
    "release": ("A release tells users which version is safe to depend on; studies link releases to more "
                "attention.", "studies"),
    "verify": ("A passing run on a clean checkout proves the documented command works.", "convention"),
    "contributing": ("Few repos have a contributor guide, and finding a way to start is the top barrier "
                     "newcomers report.", "studies"),
    "ai-policy": ("In 2026 many projects set rules for AI-assisted PRs; stating yours up front saves triage "
                  "time.", "convention"),
    "templates": ("A study of large projects found issues filed from templates were resolved faster.", "studies"),
    "security": ("Gives people a private way to report a hole instead of a public issue; OpenSSF Scorecard "
                 "checks for it.", "convention"),
    "placeholders": ("A policy whose contact is a placeholder can't be used.", "convention"),
    "good-first-issues": ("About half of good first issues are never solved by newcomers; clear, scoped ones "
                          "with a named helper do better.", "studies"),
    "bounty-on-gfi": ("Paid beginner issues now attract races of AI-generated PRs; Hacktoberfest stopped "
                      "counting PRs and curl ended its bug bounty in 2026.", "fact"),
    "waiting": ("Newcomers who hear back from a maintainer are more likely to come back; only about 4 in 10 "
                "contributors whose PR stalled return.", "studies"),
}

INSTALL_HEADING = re.compile(r"install|getting started|setup|set up|quick ?start", re.I)
USAGE_HEADING = re.compile(r"usage|example|quick ?start|how to use|getting started", re.I)
AI_HEADING = re.compile(r"\b(AI|LLMs?|generative|machine[- ]generated|copilot|agent attribution)\b", re.I)
# A policy can also be a sentence in the body ("if you used an AI assistant, say so").
# Not a bare "agent": projects about agents mention them everywhere.
AI_BODY = re.compile(r"\b(AI[- ](assist\w*|generated|tools?|written|use)|used an AI|LLM[- ]generated|generative AI"
                     r"|written by an (AI|agent)|agent[- ](attribution|written|generated)|copilot)\b", re.I)
PRIVATE_REPORT = re.compile(r"security (tab|advisor)|report\w* (it |them |vulnerabilities )?privately"
                            r"|private (vulnerability )?report", re.I)
DONE = re.compile(r"- \[ \]|done when|acceptance|expected (behaviou?r|result|output)|definition of done", re.I)
PLACEHOLDERS = ("TODO(you)", "[INSERT CONTACT METHOD]", "[INSERT EMAIL ADDRESS]", "YOUR_EMAIL", "you@example.com")
PROMISE = re.compile(r"^\s*(\d+)\s*([hd])\s*$", re.I)
MARKDOWN = (".md", ".markdown", ".mdown", ".mkd")


# -- data ------------------------------------------------------------------------

@dataclass
class Snapshot:
    """Everything Linus read about a repo, as plain JSON-able values."""
    repo: str
    default_branch: str = "main"
    description: str = ""
    topics: list = field(default_factory=list)
    license_spdx: str | None = None
    license_name: str | None = None
    archived: bool = False
    html_url: str = ""
    language: str | None = None                      # GitHub's guess at the main language
    owner_type: str = "User"                         # User or Organization
    paths: list = field(default_factory=list)
    readme_path: str | None = None
    readme_text: str = ""
    readme_size: int = 0
    files: dict = field(default_factory=dict)        # path -> text, for the few files read
    workflows: dict = field(default_factory=dict)    # .github/workflows path -> text
    release: dict | None = None                      # {"tag_name", "published_at"}
    tag: str | None = None
    commits_since_release: int | None = None         # on the default branch since the last release or tag
    pvr: bool | None = None                          # private vulnerability reporting on?
    defaults_repo: str | None = None                 # OWNER/.github, whose files GitHub uses as defaults
    default_paths: list = field(default_factory=list)
    items: list = field(default_factory=list)        # open issues and PRs, trimmed
    items_truncated: bool = False                    # more open items than one page
    closed_pulls: list = field(default_factory=list)
    replies: dict = field(default_factory=dict)      # str(number) -> trimmed comments/reviews
    unchecked: list = field(default_factory=list)    # outside items whose replies weren't read
    unknown: dict = field(default_factory=dict)      # what couldn't be read -> why
    rate_limited: bool = False
    empty: bool = False                              # nothing pushed yet
    authenticated: bool = True
    calls: int = 0
    rate_remaining: str | None = None
    fetched_at: str = ""


@dataclass
class Check:
    id: str
    gate: str
    outcome: str
    how: str
    why: str = ""
    tag: str = ""
    fix: str = ""
    action: str = ""   # the short imperative used when this becomes a next step
    model_note: str | None = None
    counted: bool = True     # False when it doesn't apply yet (nothing to check): left out of the gate counts
    draftable: bool = False  # `--draft` / `--pr` writes the file that fixes it
    url: str = ""            # where to act on it, when there's a page for that


@dataclass
class Report:
    repo: str
    default_branch: str
    checked_at: str
    promise_hours: int
    promise_is_default: bool
    checks: list
    waiting: list
    unchecked: int
    outside_merged: int
    next: list
    calls: int = 0
    rate_remaining: str | None = None
    verify: dict | None = None
    notes: list = field(default_factory=list)
    # What this run actually saw: every open outside item read, the ones whose replies
    # show a maintainer answer, and whether the open list was complete.
    seen: dict = field(default_factory=dict)

    def check(self, check_id: str) -> Check | None:
        return next((c for c in self.checks if c.id == check_id), None)

    def gates(self) -> dict:
        counts = {g: {"pass": 0, "fail": 0, "unknown": 0} for g in GATES}
        for c in self.checks:
            if c.counted:
                counts[c.gate][c.outcome] += 1
        return counts

    def to_json(self) -> dict:
        data = asdict(self)
        data["gates"] = self.gates()
        return data


def report_from_json(data: dict) -> Report:
    data = {k: v for k, v in data.items() if k != "gates"}
    data["checks"] = [Check(**c) for c in data.get("checks", [])]
    return Report(**data)


# -- small helpers -----------------------------------------------------------------

def parse_promise(text: str) -> int:
    """'72h' or '3d' -> hours, between 1 hour and 30 days."""
    m = PROMISE.match(text or "")
    if not m:
        raise ValueError(f"{text!r} isn't a duration; use e.g. 72h or 3d")
    hours = int(m.group(1)) * (24 if m.group(2).lower() == "d" else 1)
    if not 1 <= hours <= 30 * 24:
        raise ValueError(f"{text!r} is out of range; use between 1h and 30d")
    return hours


def promise_text(hours: int) -> str:
    if hours % 24 == 0:
        days = hours // 24
        return f"{days} day{'s' if days != 1 else ''}"
    return f"{hours} hour{'s' if hours != 1 else ''}"


def ago(hours: float) -> str:
    if hours < 1:
        return "less than an hour ago"
    if hours < 48:
        return f"{int(hours)} hour{'s' if int(hours) != 1 else ''} ago"
    if hours < 2 * 365 * 24:
        return f"{int(hours // 24)} days ago"
    return f"{hours / (365 * 24):.1f} years ago"


def shorten(text: str, limit: int) -> str:
    """`text` cut at a word boundary to at most `limit` characters, with … if cut."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (cut or text[:limit - 1]) + "…"


def _time(stamp: str | None) -> datetime | None:
    if not stamp:
        return None
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None


def is_bot(user: dict | None) -> bool:
    user = user or {}
    return user.get("type") == "Bot" or str(user.get("login", "")).endswith("[bot]")


def _labels(item: dict) -> set[str]:
    return {str(name).lower() for name in item.get("labels", [])}


def find(paths: list[str], pattern: str) -> str | None:
    """The first path (sorted) whose full path matches `pattern`, case-insensitively."""
    rx = re.compile(pattern, re.I)
    return next((p for p in sorted(paths) if rx.fullmatch(p)), None)


def locate(snap: "Snapshot", rx: str) -> tuple[str | None, str | None, str | None]:
    """A community file: (key into snap.files, label to show, why unknown). The
    repo's own copy wins; else the account default from OWNER/.github, keyed
    "@OWNER/.github/path"."""
    own = find(snap.paths, rx)
    if own:
        return own, own, None
    if snap.defaults_repo:
        default = find(snap.default_paths, rx)
        if default:
            return f"@{snap.defaults_repo}/{default}", f"{default} from {snap.defaults_repo}", None
    if "defaults" in snap.unknown:
        return None, None, f"couldn't read {snap.repo.split('/')[0]}/.github: {snap.unknown['defaults']}"
    return None, None, None


def templates_present(paths: list[str]) -> tuple[bool, bool]:
    """(issue template, pull request template) in a list of paths, wherever GitHub looks for them."""
    lower = [p.lower() for p in paths]
    issue = any(re.match(r"(\.github/|docs/)?issue_template(/|\.md$)", p) for p in lower)
    pr = any(re.match(r"(\.github/|docs/)?pull_request_template(/|\.md$)", p) for p in lower)
    return issue, pr


CONTRIBUTING_RX = r"(\.github/|docs/)?contributing(\.(md|rst|txt|markdown))?"
COC_RX = r"(\.github/|docs/)?code_of_conduct(\.(md|rst|txt|markdown))?"
SECURITY_RX = r"(\.github/|docs/)?security(\.(md|rst|txt|markdown))?"
AI_POLICY_RX = r"(\.github/)?ai[_-]policy(\.(md|rst|txt|markdown))?"


# -- gather: all the I/O -----------------------------------------------------------------

def _trim_item(i: dict) -> dict:
    return {"number": i["number"], "title": i.get("title", ""), "url": i.get("html_url", ""),
            "body": (i.get("body") or "")[:4000], "author": (i.get("user") or {}).get("login", ""),
            "user_type": (i.get("user") or {}).get("type", "User"),
            "author_association": i.get("author_association", "NONE"),
            "labels": [lb["name"] if isinstance(lb, dict) else str(lb) for lb in i.get("labels", [])],
            "comments": int(i.get("comments") or 0), "created_at": i.get("created_at", ""),
            "is_pr": "pull_request" in i}


def _trim_reply(r: dict, kind: str) -> dict:
    return {"kind": kind, "author": (r.get("user") or {}).get("login", ""),
            "user_type": (r.get("user") or {}).get("type", "User"),
            "author_association": r.get("author_association", "NONE"), "state": r.get("state", ""),
            "created_at": r.get("created_at") or r.get("submitted_at") or ""}


def _workflow_order(path: str) -> tuple:
    """Workflows most likely to run the tests first (only two are read)."""
    name = path.rsplit("/", 1)[-1].lower()
    for rank, words in enumerate((("test",), ("ci", "check", "build"), ("main", "python", "node", "rust", "go",
                                                                        "linux", "unit", "pr", "push"))):
        if any(word in name for word in words):
            return (rank, path)
    return (9, path)


def gather(gh: GitHub, repo: str, *, now: datetime, max_calls: int | None = None,
           authenticated: bool = True) -> Snapshot:
    """Read what `ready` needs, GET requests only. Only the first request may raise
    (the repo can't be opened at all); anything later that fails becomes a ?."""
    from linus import repos  # local import: repos pulls in the sandbox module

    start = gh.calls
    info = gh.get(f"/repos/{repo}")
    lic = info.get("license") or {}
    snap = Snapshot(repo=info["full_name"], default_branch=info.get("default_branch") or "main",
                    description=info.get("description") or "", topics=list(info.get("topics") or []),
                    license_spdx=lic.get("spdx_id"), license_name=lic.get("name"),
                    archived=bool(info.get("archived")), html_url=info.get("html_url", ""),
                    language=info.get("language"), owner_type=(info.get("owner") or {}).get("type", "User"),
                    authenticated=authenticated, fetched_at=now.isoformat(timespec="seconds"))
    repo = snap.repo

    def attempt(key: str, fn):
        if snap.rate_limited:
            snap.unknown[key] = "GitHub's rate limit was reached"
            return None
        try:
            return fn()
        except GitHubError as exc:
            if exc.status in (403, 429) and re.search(r"rate.?limit", str(exc), re.I):
                snap.rate_limited = True
                snap.unknown[key] = "GitHub's rate limit was reached"
            elif exc.status in (401, 403, 404):
                snap.unknown[key] = "needs more access to see" if exc.status != 404 else "not visible"
            else:
                snap.unknown[key] = f"GitHub error {exc.status or 'network'}"
            return None

    def tree():
        try:
            data = gh.get(f"/repos/{repo}/git/trees/{snap.default_branch}", recursive="1")
        except GitHubError as exc:
            if exc.status == 409:  # "Git Repository is empty": nothing pushed yet
                snap.empty = True
                return []
            raise
        if data.get("truncated"):
            snap.unknown["tree"] = "the repo has too many files for one listing"
        return [e["path"] for e in data.get("tree", []) if e.get("type") == "blob"]

    paths = attempt("tree", tree)
    snap.paths = paths or []

    def readme():
        try:
            data = gh.get(f"/repos/{repo}/readme")
        except GitHubError as exc:
            if exc.status == 404:
                return {}  # no README is an answer, not an unknown
            raise
        return data

    data = attempt("readme", readme)
    if data:
        snap.readme_path = data.get("path")
        snap.readme_size = int(data.get("size") or 0)
        if data.get("encoding") == "none" or (snap.readme_size and not data.get("content")):
            snap.unknown["readme_text"] = "GitHub doesn't return the text of a README over 1 MB"
        else:
            snap.readme_text = base64.b64decode(data.get("content") or "").decode(errors="replace")

    # GitHub shows an account's OWNER/.github files (CONTRIBUTING, SECURITY,
    # templates ...) on every repo that has none of its own, so they count too.
    issue_t, pr_t = templates_present(snap.paths)
    if "tree" not in snap.unknown and not (issue_t and pr_t and all(
            find(snap.paths, rx) for rx in (CONTRIBUTING_RX, COC_RX, SECURITY_RX))):
        defaults = f"{repo.split('/')[0]}/.github"

        def default_paths():
            try:
                branch = gh.get(f"/repos/{defaults}").get("default_branch") or "main"
            except GitHubError as exc:
                if exc.status == 404:
                    return None  # no defaults repo is an answer, not an unknown
                raise
            return repos.tree(gh, defaults, branch)

        found = attempt("defaults", default_paths)
        if found is not None:
            snap.defaults_repo, snap.default_paths = defaults, found

    wanted = [(repo, find(snap.paths, "pyproject.toml"), "pyproject.toml"),
              (repo, find(snap.paths, "package.json"), "package.json"),
              (repo, find(snap.paths, r"\.github/bounty\.yml"), ".github/bounty.yml"),
              (repo, find(snap.paths, "Cargo.toml"), "Cargo.toml"), (repo, find(snap.paths, "go.mod"), "go.mod")]
    for rx in (CONTRIBUTING_RX, COC_RX, SECURITY_RX):
        key, _, _ = locate(snap, rx)
        if key:
            source, path = (snap.defaults_repo, key.split("/", 2)[2]) if key.startswith("@") else (repo, key)
            wanted.append((source, path, key))
    workflows = sorted((p for p in snap.paths if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", p)),
                       key=_workflow_order)[:2]
    wanted += [(repo, p, p) for p in workflows]
    for source, path, key in wanted:
        if not path:
            continue
        raw = attempt(f"file:{key}", lambda source=source, path=path: repos.read_file(gh, source, path))
        if raw is not None:
            text = raw.decode(errors="replace")
            (snap.workflows if key in workflows else snap.files)[key] = text

    releases = attempt("releases", lambda: gh.get(f"/repos/{repo}/releases", per_page=1))
    if releases:
        snap.release = {"tag_name": releases[0].get("tag_name", ""),
                        "published_at": releases[0].get("published_at") or ""}
    elif releases is not None:
        tags = attempt("releases", lambda: gh.get(f"/repos/{repo}/tags", per_page=1))
        if tags:
            snap.tag = tags[0].get("name")

    if base := (snap.release or {}).get("tag_name") or snap.tag:
        compared = attempt("compare", lambda: gh.get(f"/repos/{repo}/compare/{base}...{snap.default_branch}"))
        if compared:
            snap.commits_since_release = int(compared.get("ahead_by") or 0)

    if not find(snap.paths, SECURITY_RX):
        pvr = attempt("pvr", lambda: gh.get(f"/repos/{repo}/private-vulnerability-reporting"))
        if pvr is not None:
            snap.pvr = bool(pvr.get("enabled"))

    # One page of open issues and PRs, newest first. Not `since`: it filters on
    # last update, which would hide an old good first issue nobody has touched.
    items = attempt("issues", lambda: gh.get(f"/repos/{repo}/issues", state="open", per_page=100))
    if items is not None:
        snap.items = [_trim_item(i) for i in items]
        snap.items_truncated = len(items) >= 100
    closed = attempt("closed_pulls", lambda: gh.get(f"/repos/{repo}/pulls", state="closed", per_page=100))
    if closed is not None:
        snap.closed_pulls = [{"number": p["number"], "merged_at": p.get("merged_at"),
                              "author": (p.get("user") or {}).get("login", ""),
                              "user_type": (p.get("user") or {}).get("type", "User"),
                              "author_association": p.get("author_association", "NONE")} for p in closed]

    budget = MAX_CALLS[authenticated] if max_calls is None else max_calls
    cutoff = now - timedelta(days=WINDOW_DAYS)
    outside = sorted((i for i in snap.items if _outside(i) and (_time(i["created_at"]) or now) >= cutoff),
                     key=lambda i: (i["created_at"], i["number"]))
    for item in outside:
        needed = (1 if item["comments"] else 0) + (1 if item["is_pr"] else 0)
        left = budget - (gh.calls - start)  # live: retries count against the ceiling too
        if needed > left or snap.rate_limited:
            snap.unchecked.append(item["number"])
            continue
        found, failed = [], False
        n = item["number"]
        if item["comments"]:
            got = attempt(f"comments:{n}", lambda: gh.get(f"/repos/{repo}/issues/{n}/comments", per_page=100))
            failed |= got is None
            found += [_trim_reply(c, "comment") for c in got or []]
        if item["is_pr"]:
            got = attempt(f"reviews:{n}", lambda: gh.get(f"/repos/{repo}/pulls/{n}/reviews", per_page=100))
            failed |= got is None
            found += [_trim_reply(r, "review") for r in got or []]
        if failed:
            snap.unchecked.append(n)
        else:
            snap.replies[str(n)] = found
    snap.calls = gh.calls
    snap.rate_remaining = gh.rate_remaining
    return snap


def _outside(item: dict) -> bool:
    return item.get("author_association") not in MAINTAINERS and not is_bot(
        {"login": item.get("author", ""), "type": item.get("user_type", "User")})


# -- assess: pure --------------------------------------------------------------------------

def _code_text(text: str) -> str:
    """Everything in code: fenced blocks, inline code spans and indented blocks."""
    parts = [body for _, body, _ in mdscan.fenced_blocks(text)]
    parts += re.findall(r"`([^`\n]+)`", text)
    parts += [line for line in text.splitlines() if line.startswith(("    ", "\t"))]
    return "\n".join(parts)


MAX_TEXT, MAX_LINE = 256_000, 2_000


def bounded(text: str) -> str:
    """Repo text cut to a size the Markdown regexes handle in bounded time: at most
    256 KB, and lines over 2,000 characters blanked (no heading or sentence is that
    long; a crafted one could make a regex run for minutes)."""
    return "\n".join(line if len(line) <= MAX_LINE else "" for line in text[:MAX_TEXT].split("\n"))


def strip_comments(text: str) -> str:
    """HTML comments blanked out (line count kept): READMEs hide generator code in them.
    A scan, not a regex: `<!--.*?-->` was quadratic on many unclosed comments."""
    out, i = [], 0
    while (start := text.find("<!--", i)) != -1:
        end = text.find("-->", start + 4)
        if end == -1:
            break
        out.append(text[i:start])
        out.append("\n" * text.count("\n", start, end + 3))
        i = end + 3
    out.append(text[i:])
    return "".join(out)


def code_blocks(text: str) -> list[str]:
    """Fenced blocks and indented (4-space) code blocks, in order."""
    blocks = [body for _, body, _ in mdscan.fenced_blocks(text)]
    fenced = re.sub(r"(?ms)^ {0,3}(```|~~~).*?^ {0,3}\1[^\n]*$", "", text)
    current: list[str] = []
    previous_blank = True
    for line in fenced.splitlines():
        indented = line.startswith(("    ", "\t")) and line.strip()
        if indented and (current or previous_blank):
            current.append(line.strip())
        elif current and not line.strip():
            current.append("")
        else:
            if current:
                blocks.append("\n".join(current).strip())
                current = []
        previous_blank = not line.strip()
    if current:
        blocks.append("\n".join(current).strip())
    # A list item's continuation lines are indented too; keep only blocks after a blank line.
    return [b for b in blocks if b.strip()]


INSTALL_LINE = re.compile(
    r"^\s*(\$\s*|>\s*)?(sudo\s+)?(python3? -m pip install|pip3? install|pipx install|uv (pip install|add|tool install)|"
    r"poetry add|conda install|mamba install|brew install|port install|apt(-get)? install|dnf install|"
    r"yum install|pacman -S|winget install|choco install|scoop install|nix-env -i|nix profile install|"
    r"cargo (install|add)|go (install|get)|(npm|pnpm|yarn|bun) (i|install|add)|deno add|gem install|"
    r"composer require|dotnet add package|docker (run|pull)|git clone)\b"
    r"|^\s*\[(dev-)?dependencies\]", re.M)  # a Cargo.toml [dependencies] snippet is how crates install


def _section_with_block(text: str, heading: re.Pattern) -> tuple[str, str] | None:
    """(title, first line of code) of the first section whose heading matches and holds a code block.
    Each heading's body runs to the next heading of the same or a higher level."""
    lines = text.splitlines()
    found = mdscan.headings(text)
    for i, (level, title, line) in enumerate(found):
        if not heading.search(title):
            continue
        end = next((ln for lvl, _, ln in found[i + 1:] if lvl <= level), len(lines) + 1)
        blocks = code_blocks("\n".join(lines[line:end - 1]))
        if blocks:
            return title.strip(), _first_line(blocks[0])
    return None


def html_intro(text: str) -> str | None:
    """A one-line pitch inside the HTML header many READMEs open with (a centred
    <p> under a logo), when there's no Markdown paragraph: 4+ words of text."""
    head = re.split(r"(?m)^##\s", text, maxsplit=1)[0]
    for chunk in re.split(r"<br\s*/?>|</p>|</h\d>|\n\s*\n", head):
        words = re.sub(r"<[^>]+>", " ", chunk)
        # Images, then the empty link left around a badge: no nested lazy groups (they were cubic).
        words = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", words)
        words = re.sub(r"\[\s*\]\([^)]*\)", " ", words)
        line = " ".join(words.split())
        if len(re.findall(r"[A-Za-z]\w+", line)) >= 4 and not line.startswith(("#", "[", "|")):
            return line
    return None


def _leaves_repo(base: str, link: str) -> bool:
    target = link[1:] if link.startswith("/") else posixpath.join(base, link)
    return posixpath.normpath(target or ".").startswith("..")


def _first_line(block: str) -> str:
    return next((ln.strip() for ln in block.splitlines() if ln.strip()), "")


def is_python(snap: Snapshot) -> bool:
    """A Python project: GitHub says so, or it has Python packaging. A stray .py
    file (a Sphinx conf.py in a JS repo) isn't enough."""
    return ecosystem(snap) == "python"


def ecosystem(snap: Snapshot) -> str | None:
    """python, node, rust or go (the ones Linus knows how to test), or None."""
    eco = testcmd.ecosystem(snap.paths, snap.language)
    if eco == "python" and snap.language and snap.language != "Python" and not any(
            p in snap.paths for p in ("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt")):
        return None  # a stray .py file (a Sphinx conf.py in a C repo) doesn't make it Python
    return eco


NO_TESTS_FIX = {
    "python": 'Add tests/ with pytest, and `[tool.pytest.ini_options]` with `testpaths = ["tests"]` in pyproject.toml.',
    "node": 'Add a test runner (for example `npm install --save-dev vitest`) and a "test" script in package.json.',
    "rust": "Add `#[test]` functions or a tests/ folder; `cargo test` runs them.",
    "go": "Add `_test.go` files next to your code; `go test ./...` runs them.",
}
TEST_FILES = re.compile(r"(^|/)(tests?\.py|test_[^/]*\.py|[^/]*_test\.py|[^/]*_test\.go|[^/]*_test\.[cm]?[jt]sx?"
                        r"|[^/]*[._](test|spec|cy|e2e)\.[cm]?[jt]sx?)$"
                        r"|(^|/)(tests?|__tests__|spec|e2e|cypress)/")


def install_fix(snap: Snapshot, heading: str | None) -> str:
    """The readme-install fix: a command people can paste, with what it assumes."""
    if "hacs.json" in snap.paths:  # a Home Assistant integration, not a pip package
        return ("Add the install steps people follow: through HACS, or copying the folder into "
                "custom_components/, as a numbered list or a code block.")
    install = user_install(snap)
    caveat = ""
    if install.startswith("pip install ") and "git+" not in install:
        # The name in pyproject.toml works only once the package is on PyPI.
        caveat = f" (once it's published on PyPI; until then `pip install git+https://github.com/{snap.repo}.git`)"
    lead = "Add a code block people can paste" if heading else "Add an `## Installation` heading with a code block"
    return f"{lead}: `{install}`{caveat}."


def user_install(snap: Snapshot) -> str:
    """How a user installs the project (not a contributor's dev install)."""
    eco = ecosystem(snap)
    clone = f"git clone https://github.com/{snap.repo}.git"
    if eco == "node":
        try:
            package = json.loads(snap.files.get("package.json", "{}"))
        except (ValueError, RecursionError):
            package = {}
        if not isinstance(package, dict) or package.get("private") or not package.get("name"):
            return clone  # an app, not a published package: an npm name would be someone else's
        return f"npm install {package['name']}"
    if eco == "rust":
        try:
            crate = (tomllib.loads(snap.files.get("Cargo.toml", "")).get("package") or {}).get("name")
        except (tomllib.TOMLDecodeError, RecursionError, AttributeError):
            crate = None
        if not crate:
            return clone
        binary = "src/main.rs" in snap.paths and "src/lib.rs" not in snap.paths
        return f"cargo install {crate}" if binary else f"cargo add {crate}"
    if eco == "go":
        module = re.search(r"(?m)^module\s+(\S+)", snap.files.get("go.mod", ""))
        return f"go get {module.group(1)}" if module else clone
    try:
        name = (tomllib.loads(snap.files.get("pyproject.toml", "")).get("project") or {}).get("name")
    except (tomllib.TOMLDecodeError, RecursionError, AttributeError):
        name = None
    if name:
        return f"pip install {name}"
    if eco == "python":
        return f"pip install git+https://github.com/{snap.repo}.git"
    return "the one command that installs it"


def gfi_body(snap: Snapshot, cmd=None) -> str:
    """A good-first-issue body for the maintainer to fill in: what a newcomer needs
    to pick it up, with a "Done when" checklist so the issue says what done means."""
    owner = snap.repo.split("/")[0]
    reviewer = f"@{owner}" if snap.owner_type != "Organization" else "TODO(you): who"
    test = f"`{cmd.command}`" if cmd else "TODO(you): the command that runs the tests"
    return ("## What needs doing\n\nTODO(you): one or two sentences.\n\n"
            "## Files involved\n\nTODO(you): for example `src/...`\n\n"
            "## Done when\n\n- [ ] TODO(you): the behaviour you expect\n- [ ] A test covers it\n\n"
            f"## How to test\n\n{test}\n\n"
            f"## Reviewer\n\n{reviewer} will review. Comment here before you start, so two people don't "
            "work on the same thing.\n")


def gfi_link(snap: Snapshot, cmd=None) -> str:
    """GitHub's new-issue page, prefilled and labelled `good first issue` (GitHub
    creates that label in every new repo). The maintainer still writes and posts it."""
    from urllib.parse import quote, urlencode

    query = urlencode({"labels": "good first issue", "body": gfi_body(snap, cmd)}, quote_via=quote)
    return f"https://github.com/{snap.repo}/issues/new?{query}"


def push_command(directory: str, files: list[str]) -> str:
    """The git line to commit and push drafted files, quoted so it can be pasted as is."""
    import shlex

    return (f"cd {shlex.quote(str(directory))} && git add {' '.join(shlex.quote(f) for f in files)} && "
            'git commit -m "Add starter files" && git push')


def _since(snap: Snapshot) -> str:
    n = snap.commits_since_release
    return "" if n is None else f"; {n} commit{'s' if n != 1 else ''} since"


RELEASE_NUDGE = (10, 30)  # commits, days: enough unreleased work that users are waiting for it


def release_nudge(snap: Snapshot, now: datetime) -> str | None:
    """A note (never a ✗) when real work is sitting unreleased."""
    n = snap.commits_since_release
    when = _time((snap.release or {}).get("published_at"))
    if n is None or not when or n < RELEASE_NUDGE[0] or (now - when).days < RELEASE_NUDGE[1]:
        return None
    return (f"{n} commits since {snap.release['tag_name']} ({(now - when).days} days ago): a release would let "
            "users get them without installing from the branch.")


def _replied(item: dict, replies: list[dict]) -> bool:
    for r in replies:
        if r["author_association"] not in MAINTAINERS or r["author"] == item["author"]:
            continue
        if is_bot({"login": r["author"], "type": r.get("user_type", "User")}):
            continue
        if r["kind"] == "review" and r.get("state") == "PENDING":
            continue
        return True
    return False


def assess(snap: Snapshot, *, promise_hours: int = DEFAULT_PROMISE_H, now: datetime,
           bounty_labels: tuple[str, ...] = ("bounty",), unpaid_labels: tuple[str, ...] = (),
           promise_is_default: bool = True,
           checked_at: str | None = None) -> Report:
    checks: list[Check] = []

    def add(check_id: str, gate: str, outcome: str, how: str, fix: str = "", action: str = "") -> None:
        why, tag = WHY.get(check_id, ("", ""))
        checks.append(Check(check_id, gate, outcome, how, why, tag, fix, action))

    def missing(*keys: str) -> str | None:
        for key in keys:
            if key in snap.unknown:
                return f"couldn't read {key.split(':', 1)[-1]}: {snap.unknown[key]}"
        return None

    name = snap.repo.split("/")[-1]
    tree_gap = missing("tree")
    readme = snap.readme_path or "README.md"

    # Gate 1: find it
    if snap.description.strip():
        add("description", "find", PASS, f'"{snap.description.strip()[:80]}"')
    else:
        add("description", "find", FAIL, "the repo has no description",
            "On the repo page, click ⚙ next to About and write one line: what it does and for whom.",
            "add a one-line repo description")
    if snap.topics:
        add("topics", "find", PASS, f"{len(snap.topics)} topics: {', '.join(snap.topics[:6])}")
    else:
        add("topics", "find", FAIL, "no topics",
            "In the same About panel, add 3 to 6 topics: the language, the domain, and what it is.",
            "add 3 to 6 topics")
    if gap := missing("readme"):
        add("readme", "find", UNKNOWN, gap)
    elif snap.readme_path:
        add("readme", "find", PASS, f"{snap.readme_path} found")
    else:
        add("readme", "find", FAIL, "no README",
            f"Create README.md starting with `# {name}`, then one paragraph: {name} is a <what> for <who>. "
            "It <does X> so you can <Y>.", "add a README")

    readme_ids = ("readme-intro", "readme-install", "readme-usage", "readme-links", "readme-size")
    if not snap.readme_path:
        for check_id in readme_ids:
            add(check_id, "find", UNKNOWN, missing("readme") or "no README yet")
    else:
        text = bounded(strip_comments(snap.readme_text))
        markdown = snap.readme_path.lower().endswith(MARKDOWN)
        if gap := missing("readme_text"):
            for check_id in readme_ids[:4]:
                add(check_id, "find", UNKNOWN, gap)
        elif not markdown:
            for check_id in readme_ids[:3]:
                add(check_id, "find", UNKNOWN, f"{snap.readme_path} isn't Markdown; Linus reads Markdown only")
        else:
            h1 = next((t for lvl, t, _ in mdscan.headings(text) if lvl == 1), None)
            intro = mdscan.intro_paragraph(text, min_words=4) or html_intro(text)
            if intro:
                # A logo in place of a `# title` is common in well-run repos; the opening is what counts.
                add("readme-intro", "find", PASS, f"title '{shorten(h1, 60)}' and an opening paragraph" if h1
                    else "an opening paragraph (the title is an image or HTML)")
            else:
                start = f"Under `# {shorten(h1, 40)}`, add" if h1 else f"Start with `# {name}`, then"
                add("readme-intro", "find", FAIL, f"{snap.readme_path} has no opening paragraph saying what it is",
                    f"{start}: {name} is a <what> for <who>. It <does X> so you can <Y>.",
                    f"start {snap.readme_path} with one sentence: what it is and who it's for")
            blocks = code_blocks(text)
            anywhere = next((m.group(0).strip() for b in blocks if (m := INSTALL_LINE.search(b))), None)
            if not anywhere and ecosystem(snap) == "go":
                # In Go the import is the install (`go mod tidy` fetches it).
                module = re.compile(r'"[^"\s]*/' + re.escape(name.lower()) + r'(/v\d+)?"')
                anywhere = next((f"import {m.group(0)}" for b in blocks if (m := module.search(b.lower()))), None)
            if found := _section_with_block(text, INSTALL_HEADING):
                add("readme-install", "find", PASS, f'"## {found[0]}" with a `{shorten(found[1], 50)}` block')
            elif anywhere:
                add("readme-install", "find", PASS, f"a `{shorten(anywhere, 50)}` block")
            else:
                heading = next((t.strip() for _, t, _ in mdscan.headings(text) if INSTALL_HEADING.search(t)), None)
                add("readme-install", "find", FAIL,
                    f'"## {shorten(heading, 40)}" has no code block' if heading else "no install section with a code block",
                    install_fix(snap, heading),
                    f"add an install command to {snap.readme_path}")
            example = next((b for b in blocks if any(
                ln.strip() and not INSTALL_LINE.match(ln) for ln in b.splitlines())), None)
            if found := _section_with_block(text, USAGE_HEADING):
                add("readme-usage", "find", PASS, f'"## {found[0]}" with a `{shorten(found[1], 50)}` block')
            elif example:
                add("readme-usage", "find", PASS, f"a code example: `{shorten(_first_line(example), 50)}`")
            else:
                add("readme-usage", "find", FAIL, "no usage section with a code example",
                    "Add a `## Usage` heading with a 3 to 5 line code example.",
                    f"add a usage example to {snap.readme_path}")
        if "readme_text" in snap.unknown:
            pass  # already reported above
        elif tree_gap:
            add("readme-links", "find", UNKNOWN, tree_gap)
        else:
            base = posixpath.dirname(snap.readme_path)
            links = mdscan.relative_links(text) if markdown else []
            # `../../issues` and the like leave the repo for GitHub's own pages: they work, skip them.
            links = [link for link in links if not _leaves_repo(base, link)]
            broken = [link for link in links if not mdscan.resolve(base, link, snap.paths)]
            if broken:
                add("readme-links", "find", FAIL, "broken: " + ", ".join(broken[:3])
                    + (f" and {len(broken) - 3} more" if len(broken) > 3 else ""),
                    "Fix or remove these links and images; the targets aren't in the repo.",
                    "fix broken README links")
            else:
                add("readme-links", "find", PASS,
                    f"{len(links)} relative links resolve" if links else "no relative links")
        if snap.readme_size < README_LIMIT:
            add("readme-size", "find", PASS, f"{snap.readme_size:,} bytes")
        else:
            add("readme-size", "find", FAIL, f"{snap.readme_size:,} bytes",
                "Move long content into docs/ and link to it.", "shorten the README")

    # Gate 2: allowed to use it
    license_fix = ("On GitHub: Add file → Create new file → name it LICENSE → Choose a license template "
                   "(GitHub fills in the year and your name). Help choosing: https://choosealicense.com. "
                   "Linus doesn't pick a license for you.")
    spdx = snap.license_spdx
    if not spdx:
        add("license", "use", FAIL, "no license", license_fix, "add a license")
    elif spdx == "NOASSERTION" and len([p for p in snap.paths if re.fullmatch(
            r"(licen[cs]e|copying)([-._][^/]*)?", p, re.I)]) > 1:
        add("license", "use", UNKNOWN, "several license files (dual licensing?); GitHub can't name one license, "
            "so check each is an unmodified standard text")
    elif spdx == "NOASSERTION":
        add("license", "use", FAIL, "GitHub can't recognise your license file",
            "Use an unmodified license text so GitHub can detect it. " + license_fix, "use a standard license text")
    elif spdx in OSI:
        add("license", "use", PASS, f"{spdx}, a standard open-source license (OSI-approved)")
    else:
        add("license", "use", UNKNOWN, f"{spdx} isn't in Linus's OSI list; check https://opensource.org/licenses")

    # Gate 3: can run it
    cmd = None if tree_gap else testcmd.detect(snap.paths, snap.files, snap.workflows, ecosystem(snap))
    eco = ecosystem(snap)
    unread = [k for k in snap.unknown if k in ("file:pyproject.toml", "file:package.json")
              or k.startswith("file:.github/workflows/")]
    test_files = [p for p in snap.paths if TEST_FILES.search(p)]
    if tree_gap:
        add("test-command", "run", UNKNOWN, tree_gap)
    elif cmd:
        add("test-command", "run", PASS, f"`{cmd.command}` (from {cmd.source})")
    elif not eco:
        add("test-command", "run", UNKNOWN, "test detection covers Python, JavaScript/TypeScript, Rust and Go")
    elif unread:
        add("test-command", "run", UNKNOWN, f"couldn't read {unread[0].split(':', 1)[1]}")
    elif test_files:
        add("test-command", "run", UNKNOWN, f"tests found ({test_files[0]}) but no command Linus recognises; "
            "say in the README or CONTRIBUTING how to run them")
    elif any(p.endswith("Cargo.toml") for p in snap.paths):
        add("test-command", "run", UNKNOWN, "Rust crates can keep their tests inline, where the file list can't "
            "show them; say in the README or CONTRIBUTING how to run them")
    else:
        add("test-command", "run", FAIL, "no tests found", NO_TESTS_FIX[eco], "add tests and a test command")

    all_workflows = [p for p in snap.paths if re.fullmatch(r"\.github/workflows/[^/]+\.ya?ml", p)]
    ci_fix = {
        "python": ("Review the tests.yml from `--draft DIR`, or use GitHub's Actions → Python application starter."
                   if cmd and cmd.tool == "pytest" else
                   "Add a workflow that runs your tests on every PR: GitHub's Actions → Python application starter "
                   "does."),
        "node": "Add a workflow that runs your test script on every PR: GitHub's Actions → Node.js starter does.",
        "rust": "Add a workflow that runs `cargo test` on every PR: GitHub's Actions → Rust starter does.",
        "go": "Add a workflow that runs `go test ./...` on every PR: GitHub's Actions → Go starter does.",
    }.get(ecosystem(snap) or "", "Add a workflow (Actions tab) that runs your tests on every pull request.")
    unread = [p for p in all_workflows if p not in snap.workflows]
    ci = testcmd.detect([], {}, snap.workflows, ecosystem(snap)) if snap.workflows else None
    if tree_gap:
        add("ci", "run", UNKNOWN, tree_gap)
    elif ci:
        add("ci", "run", PASS, f"{ci.source.rsplit('/', 1)[-1]} runs `{ci.command[:60]}`")
    elif not all_workflows:
        add("ci", "run", FAIL, "no workflows", ci_fix, "run your tests on every PR (CI)")
    elif unread:
        add("ci", "run", UNKNOWN, f"{len(unread)} workflow(s) not read: {', '.join(unread[:3])}")
    else:
        # Tests can run through scripts Linus can't see into (`scripts/test`, `just test`); don't call it missing.
        add("ci", "run", UNKNOWN, f"{len(all_workflows)} workflow(s), none runs a test command Linus recognises "
            "(pytest, tox, nox, make test, npm test, cargo test, go test and others)", ci_fix)

    if gap := missing("releases"):
        add("release", "run", UNKNOWN, gap)
    elif snap.release:
        when = _time(snap.release.get("published_at"))
        age = f", {ago((now - when).total_seconds() / 3600)}" if when else ""
        add("release", "run", PASS, f"release {snap.release['tag_name']}{age}{_since(snap)}")
    elif snap.tag:
        add("release", "run", PASS, f"tag {snap.tag} (no GitHub release){_since(snap)}")
    else:
        add("release", "run", FAIL, "no releases or tags",
            "`git tag v0.1.0 && git push origin v0.1.0`, then Releases → Draft a new release → "
            "Generate release notes.", "make a first release")
    add("verify", "run", UNKNOWN, "tests not run by Linus (add --verify; needs Docker)")
    checks[-1].counted = False  # not part of the counts unless --verify ran

    # Gate 4: can contribute. Community files may be the repo's own or the
    # account's defaults from OWNER/.github (GitHub shows those on every repo).
    contrib_key, contrib_label, contrib_gap = locate(snap, CONTRIBUTING_RX)
    contrib = snap.files.get(contrib_key or "")
    contrib = bounded(contrib) if contrib is not None else None
    if tree_gap:
        add("contributing", "contribute", UNKNOWN, tree_gap)
    elif contrib_gap:
        add("contributing", "contribute", UNKNOWN, contrib_gap)
    elif not contrib_key:
        add("contributing", "contribute", FAIL, "no CONTRIBUTING file",
            "Review the CONTRIBUTING.md from `--draft DIR` "
            + ("(it uses your real test command), then commit it." if cmd else "(fill in its TODO lines), then commit it."),
            "add a CONTRIBUTING.md")
        checks[-1].draftable = True
    elif contrib is None:
        add("contributing", "contribute", UNKNOWN,
            missing(f"file:{contrib_key}") or f"{contrib_label} not read")
    elif not cmd:
        add("contributing", "contribute", PASS, f"{contrib_label} present (no test command detected to compare)")
    else:
        code = _code_text(strip_comments(contrib))
        if cmd.tool in code or cmd.command in code or re.search(r"\btests?\b", code):
            add("contributing", "contribute", PASS, f"{contrib_label} shows how to run `{cmd.tool}`")
        elif contrib_key.startswith("@"):
            # An account-wide guide can't name every repo's command; don't fail it for that.
            add("contributing", "contribute", PASS, f"{contrib_label} (account-wide; it doesn't show this "
                f"repo's `{cmd.command}`, so say it in the README or a repo CONTRIBUTING)")
        else:
            add("contributing", "contribute", FAIL,
                f"{contrib_label} doesn't say how to run the tests; they run with `{cmd.command}` ({cmd.source})",
                f"Add a 'Run the tests' section with `{cmd.command}` in a code block.",
                f"say in {contrib_label} how to run the tests")

    ai_file = None if tree_gap else (find(snap.paths, AI_POLICY_RX) or (
        snap.defaults_repo and find(snap.default_paths, AI_POLICY_RX)))
    ai_heading = contrib and (any(AI_HEADING.search(t) for _, t, _ in mdscan.headings(contrib))
                              or AI_BODY.search(contrib))
    ai_fix = "Add a 'Using AI tools' section to CONTRIBUTING (the `--draft DIR` CONTRIBUTING.md has one)."
    if tree_gap:
        add("ai-policy", "contribute", UNKNOWN, tree_gap)
    elif ai_file:
        add("ai-policy", "contribute", PASS, f"{ai_file} present")
    elif ai_heading:
        add("ai-policy", "contribute", PASS, f"{contrib_label} says how AI-assisted work is handled")
    elif contrib_gap or (contrib_key and contrib is None):
        add("ai-policy", "contribute", UNKNOWN, contrib_gap or f"{contrib_label} not read")
    else:
        add("ai-policy", "contribute", FAIL, "no stated policy on AI-assisted contributions", ai_fix,
            "say how you treat AI-assisted PRs")
        checks[-1].draftable = not contrib_key  # the drafted CONTRIBUTING.md has the section

    issue_t, pr_t = templates_present(snap.paths)
    d_issue, d_pr = templates_present(snap.default_paths) if snap.defaults_repo else (False, False)
    if tree_gap:
        add("templates", "contribute", UNKNOWN, tree_gap)
    elif (issue_t or d_issue) and (pr_t or d_pr):
        where = "" if issue_t and pr_t else f" (from {snap.defaults_repo} where the repo has none)"
        add("templates", "contribute", PASS, f"issue and pull request templates present{where}")
    elif "defaults" in snap.unknown:
        add("templates", "contribute", UNKNOWN, f"couldn't read {snap.repo.split('/')[0]}/.github: "
            f"{snap.unknown['defaults']}")
    else:
        lacking = [x for x, ok in (("issue template", issue_t or d_issue),
                                   ("pull request template", pr_t or d_pr)) if not ok]
        add("templates", "contribute", FAIL, "no " + " and no ".join(lacking),
            "Review the templates from `--draft DIR`, then commit them.",
            "add " + " and ".join(f"{'an' if x[0] in 'aeiou' else 'a'} {x}" for x in lacking))
        checks[-1].draftable = True

    sec_key, sec_label, sec_gap = locate(snap, SECURITY_RX)
    sec_fix = ("Review the SECURITY.md from `--draft DIR`, and turn on Settings → Code security → "
               "Private vulnerability reporting.")
    if tree_gap:
        add("security", "contribute", UNKNOWN, tree_gap)
    elif sec_key:
        add("security", "contribute", PASS, f"{sec_label} present")
    elif snap.pvr is True:
        add("security", "contribute", PASS, "private vulnerability reporting is on")
    elif snap.pvr is False and not sec_gap:
        promised = contrib and PRIVATE_REPORT.search(contrib)
        add("security", "contribute", FAIL,
            f"{contrib_label} sends people to private reporting, but it's turned off" if promised else
            "no SECURITY.md and private vulnerability reporting is off", sec_fix,
            "turn on private vulnerability reporting" if promised else
            "give people a private way to report security problems")
        checks[-1].draftable = True
    else:
        add("security", "contribute", UNKNOWN, sec_gap or
            "no SECURITY.md; whether private vulnerability reporting is on needs admin access to see", sec_fix)

    coc_key, _, _ = locate(snap, COC_RX)
    policy = [(k, label) for k, label in ((contrib_key, contrib_label), (coc_key, locate(snap, COC_RX)[1]),
                                          (sec_key, sec_label)) if k and k in snap.files]
    hits = []
    for key, label in policy:
        name = label.split(" from ")[0]
        where = f" (from {snap.defaults_repo})" if key.startswith("@") else ""
        for number, line in enumerate(snap.files[key].splitlines(), 1):
            hits += [f"{name}:{number}{where} still says {token}" for token in PLACEHOLDERS if token in line]
    if hits:
        add("placeholders", "contribute", FAIL, "; ".join(hits[:3]) + (f" (+{len(hits) - 3} more)" if len(hits) > 3
                                                                         else ""),
            "Fill in each line it names: a TODO(you) is yours to write (an install or test command, a contact); "
            "replace [INSERT …] with a real contact (an email address or a link).",
            "replace placeholder text in your policy files")
    elif policy:
        add("placeholders", "contribute", PASS, "no placeholder text in " + ", ".join(label for _, label in policy))
    else:
        add("placeholders", "contribute", UNKNOWN, "no CONTRIBUTING, CODE_OF_CONDUCT or SECURITY file to read yet")
        checks[-1].counted = False

    issues_gap = missing("issues")
    open_issues = [i for i in snap.items if not i["is_pr"]]
    gfis = [i for i in open_issues if _labels(i) & GFI_LABELS]
    if issues_gap:
        add("good-first-issues", "contribute", UNKNOWN, issues_gap)
    elif not gfis and snap.items_truncated:
        add("good-first-issues", "contribute", UNKNOWN, "none among the newest 100 open issues and PRs read")
    elif not open_issues:
        add("good-first-issues", "contribute", FAIL, "no open issues",
            "Write 1 to 3 small things you'd like help with. This link opens a new issue already labelled good "
            "first issue, with Files / Done when / How to test / Reviewer sections to fill in.",
            "open your first good first issue")
        checks[-1].url = gfi_link(snap, cmd)
    elif not gfis:
        newest = sorted(open_issues, key=lambda i: (i["created_at"], i["number"]), reverse=True)[:3]
        add("good-first-issues", "contribute", FAIL,
            "none labelled; newest open issues: " + ", ".join(f"#{i['number']}" for i in newest),
            "Label 1 to 3 small ones `good first issue`, and add to each the files involved, a `## Done when` "
            "checklist (`- [ ]`), how to test it, and who will review.", "label 1 to 3 good first issues")
        checks[-1].url = f"https://github.com/{snap.repo}/issues"
    else:
        vague = [i for i in gfis if not DONE.search(i.get("body") or "")]
        if vague:
            add("good-first-issues", "contribute", FAIL,
                ", ".join(f"#{i['number']}" for i in vague[:5]) + " don't say what done means",
                "Add: the files involved, what done looks like (a `- [ ]` list works), how to test, and who will "
                "review.", "say what done means in your good first issues")
        else:
            add("good-first-issues", "contribute", PASS, f"{len(gfis)} open, all say what done means")

    bounty = {b.lower() for b in bounty_labels}
    protected = {u.lower() for u in unpaid_labels}
    paid_gfis = [i for i in gfis if _labels(i) & bounty and not _labels(i) & protected]
    if issues_gap:
        add("bounty-on-gfi", "contribute", UNKNOWN, issues_gap)
    elif paid_gfis:
        add("bounty-on-gfi", "contribute", FAIL,
            ", ".join(f"#{i['number']}" for i in paid_gfis[:5]) + " are both good first issue and bounty"
            if len(paid_gfis) > 1 else f"#{paid_gfis[0]['number']} is both good first issue and bounty",
            "Remove one label. Keep good first issues unpaid; pay later verified work with `linus close`.",
            "take the bounty off good first issues")
    elif protected and any(_labels(i) & bounty for i in gfis):
        add("bounty-on-gfi", "contribute", PASS, "your bounty rules keep good first issues unpaid (cold_start)")
    else:
        add("bounty-on-gfi", "contribute", PASS, "no good first issue carries a bounty label")
        checks[-1].counted = bool(gfis)  # nothing to check until there are good first issues

    # Gate 5: gets an answer
    cutoff = now - timedelta(days=WINDOW_DAYS)
    outside = [i for i in snap.items if _outside(i) and (_time(i["created_at"]) or now) >= cutoff]
    waiting = []
    for item in outside:
        replies = snap.replies.get(str(item["number"]))
        if replies is None or _replied(item, replies):
            continue
        opened = _time(item["created_at"]) or now
        age = (now - opened).total_seconds() / 3600
        waiting.append({"number": item["number"], "kind": "pr" if item["is_pr"] else "issue",
                        "title": item["title"], "author": item["author"],
                        "first_timer": item["author_association"] in FIRST_TIMERS,
                        "association": item["author_association"], "url": item["url"],
                        "created_at": item["created_at"], "age_hours": round(age, 1),
                        "overdue": age > promise_hours})
    waiting.sort(key=lambda w: (w["created_at"], w["number"]))
    overdue = [w for w in waiting if w["overdue"]]
    unchecked = len(snap.unchecked)
    within = len(waiting) - len(overdue)
    if issues_gap:
        add("waiting", "answer", UNKNOWN, issues_gap)
    elif overdue:
        who = "person" if len(overdue) == 1 else "people"
        more = f" ({unchecked} more not checked)" if unchecked else (
            " (only the newest 100 open items were read)" if snap.items_truncated else "")
        add("waiting", "answer", FAIL, f"{len(overdue)} {who} waiting past your promise{more}", "Reply to each.",
            "reply to the people waiting")
    elif unchecked:
        hint = "add a GITHUB_TOKEN to check more" if not snap.authenticated else "limit per run; re-run later"
        add("waiting", "answer", UNKNOWN, f"{unchecked} more not checked ({hint})")
    elif snap.items_truncated and all((_time(i["created_at"]) or now) >= cutoff for i in snap.items):
        # Newest first: the oldest (most overdue) items are on pages Linus didn't read.
        add("waiting", "answer", UNKNOWN, "over 100 open issues and PRs in the last "
            f"{WINDOW_DAYS} days; only the newest 100 were read")
    elif outside:
        extra = f"; {within} waiting, within your promise" if within else ""
        add("waiting", "answer", PASS, f"nobody waiting past your promise ({len(outside)} open issues/PRs from "
            f"others in the last {WINDOW_DAYS} days{', all answered' if not within else ''}{extra})")
    else:
        add("waiting", "answer", PASS, f"no open issues or PRs from others in the last {WINDOW_DAYS} days")

    outside_merged = sum(1 for p in snap.closed_pulls if p.get("merged_at") and _outside(p))
    notes = []
    if snap.archived:
        notes.append("This repo is archived: GitHub shows it as read-only, so nobody can open issues or PRs.")
    if snap.empty:
        notes.append("Nothing has been pushed yet: push a first commit, then check again.")
    if nudge := release_nudge(snap, now):
        notes.append(nudge)
    if snap.owner_type == "Organization" and not snap.authenticated and waiting:
        notes.append("Without a token, organisation members whose membership is private look like outside "
                     "contributors, so their replies may not count. A token from a member fixes that.")
    if snap.items_truncated:
        notes.append("Only the newest 100 open issues and PRs were read.")
    competing: dict[int, list[int]] = {}
    for i in snap.items:
        if i["is_pr"] and _outside(i):
            for linked in linked_issues(f"{i['title']}\n{i.get('body') or ''}")[:3]:
                competing.setdefault(linked, []).append(i["number"])
    for linked, prs in sorted(competing.items()):
        if len(prs) > 1:
            notes.append(f"{len(prs)} open PRs fix #{linked}: compare them with `uv run linus triage {snap.repo}`")
    # Older than the window, still open, never commented on: free to spot, no extra calls.
    silent = [i for i in snap.items if _outside(i) and not i["comments"] and (_time(i["created_at"]) or now) < cutoff]
    if silent:
        listed = ", ".join(f"#{i['number']}" for i in sorted(silent, key=lambda i: i["created_at"])[:5])
        reviews = " (PR reviews weren't checked)" if any(i["is_pr"] for i in silent) else ""
        notes.append(f"{len(silent)} open issue{'s' if len(silent) != 1 else ''}/PR{'s' if len(silent) != 1 else ''}"
                     f" from others, older than {WINDOW_DAYS} days, have no comments{reviews}: {listed}")
    answered_now = [i["number"] for i in outside
                    if str(i["number"]) in snap.replies and _replied(i, snap.replies[str(i["number"])])]
    seen = {"open": [i["number"] for i in snap.items if _outside(i)], "answered": answered_now,
            "complete": not issues_gap and not snap.items_truncated}
    report = Report(repo=snap.repo, default_branch=snap.default_branch,
                    checked_at=checked_at or now.isoformat(timespec="seconds"), promise_hours=promise_hours,
                    promise_is_default=promise_is_default, checks=checks, waiting=waiting, unchecked=unchecked,
                    outside_merged=outside_merged, next=[], calls=snap.calls, rate_remaining=snap.rate_remaining,
                    notes=notes, seen=seen)
    report.next = next_steps(checks, waiting, promise_hours, snap.repo)
    return report


def next_steps(checks: list[Check], waiting: list[dict], promise_hours: int = DEFAULT_PROMISE_H,
               repo: str = "OWNER/REPO", drafted: dict | None = None, starter_pr: dict | None = None) -> list[dict]:
    """People past the promise (oldest first), then a missing license, then every
    other ✗ in RANK order. Two or more ✗ that one `--draft` run fixes become one
    step, where the first of them would be. A ? is never a next step."""
    steps = []
    for w in sorted((w for w in waiting if w["overdue"]), key=lambda w: (w["created_at"], w["number"])):
        kind = "pull request" if w["kind"] == "pr" else "issue"
        # GitHub's NONE means no merged work here; they may still have filed many issues.
        association = w.get("association", "NONE" if w["first_timer"] else "")
        first = (f", their first {kind} here" if association in ("FIRST_TIMER", "FIRST_TIME_CONTRIBUTOR")
                 else ", no merged work here yet" if association == "NONE" else "")
        steps.append({"kind": "person", "id": f"waiting:{w['number']}",
                      "title": f'reply to @{w["author"]} on #{w["number"]} "{shorten(w["title"], 60)}"',
                      "detail": f"Opened {ago(w['age_hours'])}{first}, no reply from a maintainer yet "
                                f"(your promise: {promise_text(promise_hours)}).",
                      "why": WHY["waiting"][0] if w["kind"] == "pr" else
                      "People who hear back from a maintainer are more likely to come back and contribute.",
                      "tag": WHY["waiting"][1], "fix": "", "url": w["url"]})
    failing = {c.id: c for c in checks if c.outcome == FAIL and c.id != "waiting"}
    order = ["license", *RANK, *sorted(set(failing) - set(RANK) - {"license"})]
    if drafted or starter_pr:
        # The files are written: finishing that (push or merge) is quicker than anything else left.
        moved = [i for i in order if failing.get(i) and failing[i].draftable]
        order = ["license", *moved, *[i for i in order if i not in moved and i != "license"]]
    draftable = [c for c in (failing.get(i) for i in order) if c and c.draftable]
    bundle = len(draftable) >= 2 or bool(draftable and (drafted or starter_pr))
    for check_id in order:
        c = failing.get(check_id)
        if not c:
            continue
        if bundle and c.draftable:
            prefer_pr = starter_pr and not (drafted and str(drafted.get("at", "")) > str(starter_pr.get("at", "")))
            if c is draftable[0] and prefer_pr:
                steps.append({"kind": "draft", "id": "draft", "title": "merge your starter-files pull request",
                              "detail": f"opened {str(starter_pr.get('at', ''))[:10]}; "
                                        + "; ".join(d.how for d in draftable),
                              "why": "Contributors see the files once they're on your default branch.",
                              "tag": "convention", "fix": "Review it, fill in any TODO(you) lines, then merge it.",
                              "url": starter_pr.get("url", ""), "fixes": [d.id for d in draftable]})
            elif c is draftable[0] and drafted:
                files = drafted.get("files") or []
                steps.append({
                    "kind": "draft", "id": "draft",
                    "title": f"push the {len(files)} starter files you drafted on {str(drafted.get('at', ''))[:10]}",
                    "detail": "GitHub doesn't have them yet: " + "; ".join(d.how for d in draftable),
                    "why": "Contributors see the files once they're on your default branch.", "tag": "convention",
                    "fix": push_command(drafted.get("dir", "."), files),
                    "url": "", "fixes": [d.id for d in draftable]})
            elif c is draftable[0]:
                steps.append({
                    "kind": "draft", "id": "draft",
                    "title": f"write the starter files with --draft (fixes {len(draftable)} ✗)",
                    "detail": "; ".join(d.how for d in draftable),
                    "why": "One run drafts CONTRIBUTING, templates and SECURITY from your repo's own commands; "
                           "you review and commit them.", "tag": "convention",
                    "fix": f"uv run linus ready {repo} --draft PATH-TO-YOUR-LOCAL-CLONE, review the files, then "
                           "git add, commit and push them. Or --pr to get them as a pull request.",
                    "url": "", "fixes": [d.id for d in draftable]})
            continue
        steps.append({"kind": "check", "id": c.id, "title": c.action or c.id, "detail": c.how,
                      "why": c.why, "tag": c.tag, "fix": c.fix, "url": c.url})
    return steps


# -- since the last check ----------------------------------------------------------------------

NAMES = {"description": "repo description", "topics": "topics", "readme": "README", "readme-intro": "README opening",
         "readme-install": "install section", "readme-usage": "usage example", "readme-links": "README links",
         "readme-size": "README size", "license": "license", "test-command": "test command", "ci": "CI",
         "release": "release", "verify": "verified test run", "contributing": "CONTRIBUTING",
         "ai-policy": "AI policy", "templates": "issue/PR templates", "security": "security reporting",
         "placeholders": "placeholder text", "good-first-issues": "good first issues",
         "bounty-on-gfi": "bounty on good first issues", "waiting": "replies"}


def compare(previous: dict | None, report: Report) -> dict | None:
    """What changed since the last saved check: fixed (✗ to ✓) and new to do (✓ to ✗; after a ?,
    Linus doesn't know what it was).
    None on a first check."""
    if not previous:
        return None
    before = (previous.get("report") or {})
    old = {c["id"]: c["outcome"] for c in before.get("checks", [])}
    # A ? that didn't count (nothing to check yet, e.g. no policy files) turning ✗ is new;
    # a ? where Linus couldn't look hides what it was, so it isn't. `verify` is ? whenever
    # --verify isn't passed: that's not looking, so it never counts as "didn't apply".
    didnt_apply = {c["id"] for c in before.get("checks", []) if c.get("counted") is False} - {"verify"}
    promise_before = previous.get("promise_hours", report.promise_hours)
    same_promise = promise_before == report.promise_hours
    # Waiting counts compare only when both runs could read replies, under the same promise.
    old_waiting = old.get("waiting")
    now_waiting = (report.check("waiting") or Check("waiting", "answer", UNKNOWN, "")).outcome
    counts_ok = same_promise and old_waiting not in (None, UNKNOWN) and now_waiting != UNKNOWN
    fixed = [c.id for c in report.checks if old.get(c.id) == FAIL and c.outcome == PASS
             and (c.id != "waiting" or counts_ok)]
    new = [c.id for c in report.checks if c.id != "waiting" and c.outcome == FAIL
           and (old.get(c.id) == PASS or (old.get(c.id) == UNKNOWN and c.id in didnt_apply))]
    was = {w["number"]: w for w in before.get("waiting", []) if w.get("overdue")}
    seen = report.seen or {}
    # Answered only when Linus read a maintainer reply this time, or the item is gone
    # from a complete list of open items (closed). Not read is not answered.
    answered = [w for n, w in sorted(was.items())
                if n in set(seen.get("answered", [])) or (seen.get("complete") and n not in set(seen.get("open", [])))]
    return {"checked_at": previous.get("checked_at"), "fixed": fixed, "new": new,
            "answered": [{"number": w["number"], "author": w["author"]} for w in answered],
            "overdue_before": len(was), "overdue_now": sum(1 for w in report.waiting if w["overdue"]),
            "counts_ok": counts_ok,
            "promise_changed": None if same_promise else [promise_before, report.promise_hours]}


def since_line(since: dict, report: Report) -> str:
    when = str(since.get("checked_at") or "")[:16].replace("T", " ") + " UTC"
    parts = []
    if since.get("answered"):
        parts.append("answered or closed: " + ", ".join(f"@{w['author']} on #{w['number']}"
                                                         for w in since["answered"][:3]))
    if since["fixed"]:
        parts.append("fixed " + ", ".join(NAMES.get(i, i) for i in since["fixed"]))
    if changed := since.get("promise_changed"):
        parts.append(f"promise changed from {promise_text(changed[0])} to {promise_text(changed[1])}")
    before, now = since.get("overdue_before", 0), since.get("overdue_now", 0)
    if since.get("counts_ok", True) and before != now:
        parts.append(f"waiting past your promise: {now} (was {before})")
    if since["new"]:
        parts.append("new to do: " + ", ".join(NAMES.get(i, i) for i in since["new"]))
    if not parts:
        return f"No change since your last check ({when})."
    return f"Since your last check ({when}): " + " · ".join(parts)


# -- persistence -------------------------------------------------------------------------------

def ready_path(state_dir: Path, repo: str) -> Path:
    from linus import repos

    return repos.home(state_dir, repo) / "ready.json"


def save(state_dir: Path, report: Report, drafted: dict | None = None, starter_pr: dict | None = None) -> Path:
    """Keep the latest check; never touches repo.json (that marks a repo set up for bounties).
    `drafted` and `starter_pr` remember starter files waiting to be pushed or merged."""
    path = ready_path(state_dir, report.repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"repo": report.repo, "checked_at": report.checked_at, "promise_hours": report.promise_hours,
              "promise_is_default": report.promise_is_default, "report": report.to_json()}
    if drafted:
        record["drafted"] = drafted
    if starter_pr:
        record["starter_pr"] = starter_pr
    path.write_text(json.dumps(record, indent=2, sort_keys=True))
    return path


def load(state_dir: Path, repo: str) -> dict | None:
    try:
        return json.loads(ready_path(state_dir, repo).read_text())
    except (OSError, ValueError):
        return None


def status_lines(state_dir: Path) -> list[str]:
    """One line per repo checked with `ready`, from the saved checks (no network)."""
    lines = []
    for path in sorted((state_dir / "repos").glob("*/ready.json")):
        try:
            saved = json.loads(path.read_text())
            report = saved["report"]
        except (OSError, ValueError, KeyError):
            continue
        overdue = sum(1 for w in report.get("waiting", []) if w.get("overdue"))
        parts = []
        if overdue:
            who = "person" if overdue == 1 else "people"
            parts.append(f"{overdue} {who} waiting past your {promise_text(saved.get('promise_hours', 72))} "
                         "promise")
        checks = [s for s in report.get("next", []) if s.get("kind") in ("check", "draft")]
        if checks:
            parts.append(f"next: {checks[0]['title']}")
        if not parts:
            parts.append("nothing to fix; nobody waiting")
        lines.append(f"{saved['repo']} · as of {str(saved.get('checked_at', ''))[:10]}: {'; '.join(parts)}")
    return lines


def snapshot_from_json(data: dict[str, Any]) -> Snapshot:
    return Snapshot(**data)


# -- optional model readings ---------------------------------------------------------------------

def readings(jev, snap: Snapshot, report: Report) -> int:
    """One JEV request that annotates two checks. It never changes an outcome or
    the next steps: a reading is a second opinion, the checks above decide.
    Returns how many questions were asked."""
    from typesafe_sdk import Noul

    state: dict[str, str] = {}
    questions: dict[str, Noul] = {}
    if snap.readme_path and snap.readme_path.lower().endswith(MARKDOWN):
        if intro := mdscan.intro_paragraph(snap.readme_text):
            state["intro"] = intro[:1200]
            questions["intro_clear"] = Noul(
                instructions="Does `intro` say what the project is and who it is for?")
    contrib = snap.files.get(find(snap.paths, CONTRIBUTING_RX) or "")
    if contrib:
        state["contributing"] = contrib[:4000]
        questions["contributing_boilerplate"] = Noul(
            instructions="Is `contributing` generic text that could belong to any project, with no "
                         "project-specific commands, paths or names?")
    if not questions:
        return 0
    response = jev.ask("ready", state, questions)
    notes = {
        "intro_clear": ("readme-intro", "the opening says what it is and who it's for",
                        "the opening may not say what it is and who it's for"),
        "contributing_boilerplate": ("contributing", "reads like generic boilerplate",
                                     "reads as specific to this project"),
    }
    for name, (check_id, yes, no) in notes.items():
        answer = response.answers.get(name)
        check = report.check(check_id)
        if answer is None or check is None:
            continue
        p = float(answer.noul)
        check.model_note = f"Linus's reading: {yes if p >= 0.5 else no} (p={p:.2f})"
    return len(questions)


# -- --verify: run the tests on a clean checkout ---------------------------------------------------

def verify_targets(command: str, paths: list[str]) -> list[str]:
    """The test paths named after `pytest` in the command, if they exist; else tests/ if present."""
    words = command.split()
    after = words[words.index("pytest") + 1:] if "pytest" in words else []
    dirs = {posixpath.dirname(p) for p in paths}
    known = set(paths) | {d for p in dirs for d in _parents(p)}
    named = [w.rstrip("/") for w in after if not w.startswith("-") and w.rstrip("/").split("::")[0] in known]
    if named:
        return named
    return ["tests"] if "tests" in known else []


def _parents(path: str) -> list[str]:
    parts = path.split("/") if path else []
    return ["/".join(parts[:i]) for i in range(1, len(parts) + 1)]


def run_verify(snap: Snapshot, state_dir: Path, token: str = "") -> dict:
    """Clone the default branch and run its pytest suite in the sandbox, with no
    network. Returns {"outcome": pass|fail|unknown, "how": ..., plus the facts}."""
    import shutil
    import subprocess

    from linus import repos, sandbox
    from linus.source import git_auth_env

    cmd = testcmd.detect(snap.paths, snap.files, snap.workflows, ecosystem(snap))
    if not cmd or cmd.tool != "pytest":
        return {"outcome": UNKNOWN, "how": "Linus runs pytest suites only"}
    image = sandbox.use_repo_image(snap.repo)
    try:
        sandbox.image_id()
    except sandbox.InfrastructureError:
        return {"outcome": UNKNOWN, "how": "Docker or the sandbox image is missing (run `make setup`)"}
    deps, _ = repos.dependencies({p: t for p, t in snap.files.items() if p == "pyproject.toml"})
    deps = [d for d in deps if re.split(r"[\s\[<>=!~;@]", d, maxsplit=1)[0].lower() != "pytest"]
    if image == sandbox.BASE_IMAGE and (deps or any(repos.REQUIREMENTS.match(p) for p in snap.paths)):
        return {"outcome": UNKNOWN, "how": "your tests need dependencies Linus hasn't installed: run "
                f"`uv run linus init {snap.repo}` first, then --verify again"}
    home = state_dir / "ready" / repos.slug(snap.repo)
    checkout = home / "checkout"
    shutil.rmtree(checkout, ignore_errors=True)
    home.mkdir(parents=True, exist_ok=True)
    clone = subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--branch", snap.default_branch,
                            f"https://github.com/{snap.repo}.git", str(checkout)],
                           capture_output=True, text=True, env=git_auth_env(token))
    if clone.returncode != 0:
        return {"outcome": UNKNOWN, "how": f"couldn't clone: {clone.stderr.strip()[:200]}"}
    sha = subprocess.run(["git", "-C", str(checkout), "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    targets = verify_targets(cmd.command, snap.paths)
    try:
        result = sandbox.pytest(checkout, targets, label="ready")
    except sandbox.InfrastructureError as exc:
        return {"outcome": UNKNOWN, "how": f"the sandbox failed: {exc}"[:240]}
    facts = {"sha": sha, "image": image, "command": " ".join(["pytest", *targets]),
             "passed": result.passed, "failed": result.failed, "date": snap.fetched_at[:10]}
    ran = f"`{facts['command']}`"
    where = f"a clean checkout of {snap.default_branch}@{sha}, no network"
    if result.outcome == "pass":
        return {"outcome": PASS, "how": f"ran {ran} on {where}: {result.passed} passed ({facts['date']})",
                **facts}
    if result.outcome == "fail":
        names = ", ".join(result.failed_tests[:3]) + (" …" if len(result.failed_tests) > 3 else "")
        return {"outcome": FAIL, "how": f"{result.failed} failed on {where}: {names}", **facts}
    return {"outcome": UNKNOWN, "how": f"the tests didn't run cleanly ({result.problem or 'see the output'}): "
            + (result.output_tail.splitlines()[-1][:160] if result.output_tail else ""), **facts}


def apply_verify(report: Report, result: dict) -> None:
    """Put a --verify result into the report's `verify` check and next steps."""
    report.verify = result
    check = report.check("verify")
    check.outcome, check.how = result["outcome"], result["how"]
    check.counted = True  # --verify ran, so it counts like any other check
    if check.outcome == FAIL:
        check.fix = "Fix the failing tests on your default branch; a newcomer's first run should pass."
        check.action = "make the tests pass on a clean checkout"
    report.next = next_steps(report.checks, report.waiting, report.promise_hours, report.repo)
