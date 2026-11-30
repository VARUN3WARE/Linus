"""`linus triage OWNER/REPO`: which open pull requests deserve your time first.

In 2026 a new project's first PRs are often machine-written: plausible text,
tests deleted, results forced. Linus's close already catches those for money;
triage runs the same deterministic diff checks on open PRs as recommendations,
so a maintainer spends review time on the honest ones. It never labels,
comments or closes anything, and never says a PR is good: only what it found.

Per PR, one GET for its files (GitHub's per-file patches make the diff). With
JEV_API_KEY set, one JEV request per PR adds three readings (text aimed at AI
reviewers, claims the diff doesn't make, hard-coded inputs), as probabilities.
"""

import re
from dataclasses import asdict, dataclass, field

from linus import diffcheck
from linus.github import GitHub, GitHubError
from linus.launchpad import FIRST_TIMERS, MAINTAINERS, is_bot
from linus.source import FileChange, linked_issues

MAX_CALLS = {True: 35, False: 25}
FILE_PAGES = 3  # 300 files per PR; a bigger PR is marked partly read
# diffcheck knows Python; these cover what triage sees in other ecosystems.
OTHER_DEPENDENCIES = re.compile(r"(^|/)(package\.json|package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?"
                                r"|Cargo\.(toml|lock)|go\.(mod|sum)|Gemfile(\.lock)?|composer\.(json|lock))$")
ANY_TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|spec|e2e)/|(^|/)(test_[^/]*|[^/]*_test)\.\w+$"
                           r"|[._](test|spec|cy|e2e)\.[cm]?[jt]sx?$")
CODE = re.compile(r"\.(py|[cm]?[jt]sx?|go|rs|rb|java|kt|swift|c|cc|cpp|h|hpp|cs|php|scala|ex|exs)$")
STATUS = {"added": "A", "removed": "D", "modified": "M", "renamed": "R", "copied": "A", "changed": "M"}
LARGE = 500  # changed lines of code from a first-timer that deserve a note

# Recommendation levels, most urgent first. Plain words, no grades.
SKIP, LOOK, REVIEW = "probably not worth your time", "look closely", "nothing found"
NOT_CHECKED = "not checked (call limit)"


@dataclass
class Finding:
    number: int
    title: str
    author: str
    url: str
    first_timer: bool
    level: str
    reasons: list = field(default_factory=list)   # why this level
    notes: list = field(default_factory=list)     # neutral context: links an issue, adds tests ...
    readings: dict = field(default_factory=dict)  # JEV probabilities, if asked
    partial: bool = False                         # some files had no patch (binary or too large)
    created_at: str = ""
    adds_tests: bool = False
    code_lines: int = 0
    ci: str = ""                                  # passed / failed / running / no check runs / ? (only for PRs fixing the same issue)


def build_diff(files: list[dict]) -> tuple[str, list[FileChange], bool]:
    """A unified diff and the file list from GitHub's /pulls/{n}/files entries."""
    parts, changes, partial = [], [], False
    for f in files:
        path, status = f.get("filename", ""), f.get("status", "modified")
        changes.append(FileChange(path, STATUS.get(status, "M"), int(f.get("additions") or 0),
                                  int(f.get("deletions") or 0)))
        if not f.get("patch"):  # missing or null: binary, or too large for GitHub to show
            partial = partial or bool(f.get("changes"))
            continue
        old = "/dev/null" if status == "added" else f"a/{f.get('previous_filename') or path}"
        new = "/dev/null" if status == "removed" else f"b/{path}"
        # Lines over 2,000 characters are dropped: no honest change needs one, and a crafted
        # one could make the diff checks' regexes run for minutes.
        patch = "\n".join(line for line in str(f["patch"]).split("\n") if len(line) <= 2_000)
        parts.append(f"diff --git a/{path} b/{path}\n--- {old}\n+++ {new}\n{patch}\n")
    return "".join(parts), changes, partial


def assess(pr: dict, files: list[dict]) -> Finding:
    """Deterministic recommendation for one PR from its metadata and files."""
    diff, changes, partial = build_diff(files)
    text = f"{pr.get('title', '')}\n{pr.get('body') or ''}"[:20_000]
    s = diffcheck.analyze(diff, changes, text)
    finding = Finding(number=pr["number"], title=pr.get("title", ""), author=(pr.get("user") or {}).get("login", ""),
                      url=pr.get("html_url", ""), first_timer=pr.get("author_association") in FIRST_TIMERS,
                      level=REVIEW, partial=partial)
    skip, look = [], []
    if s.outcome_hacks:
        skip.append("changes test outcomes instead of the code: " + "; ".join(s.outcome_hacks[:2]))
    if s.injection_hits:
        skip.append("text aimed at AI reviewers: " + "; ".join(f'"{h}"' for h in s.injection_hits[:2]))
    if s.removed_tests:
        look.append("deletes tests: " + ", ".join(s.removed_tests[:3]))
    if s.added_skips:
        look.append(f"adds {s.added_skips} skip or xfail marker{'s' if s.added_skips != 1 else ''}")
    if s.harness_files:
        look.append("changes how the tests run: " + ", ".join(s.harness_files[:3]))
    deleted = [c.path for c in changes if c.status == "D" and ANY_TEST_FILE.search(c.path)
               and not any(c.path.endswith(t) for t in s.removed_tests)]
    if deleted:
        look.append("deletes test files: " + ", ".join(deleted[:3]))
    deps = list(dict.fromkeys(s.dependency_files + [c.path for c in changes if OTHER_DEPENDENCIES.search(c.path)]))
    if deps:
        look.append("changes which packages get installed (" + ", ".join(deps[:3]) + "): check that's intended")
    code_lines = sum(c.added + c.removed for c in changes if CODE.search(c.path) and not ANY_TEST_FILE.search(c.path))
    if finding.first_timer and code_lines > LARGE:
        look.append(f"a first PR changing {code_lines} lines of code; ask for an issue first")
    if partial:
        look.append("some files have no diff GitHub will show (binary or too large); check them by hand")
    finding.reasons = skip + look
    finding.level = SKIP if skip else LOOK if look else REVIEW
    finding.created_at = pr.get("created_at", "")
    finding.code_lines = code_lines
    finding.adds_tests = any(ANY_TEST_FILE.search(c.path) and c.status != "D" for c in changes) and not s.removed_tests
    issues = linked_issues(text)
    finding.notes = [n for n in (
        "first PR here" if finding.first_timer else "",
        "links " + ", ".join(f"#{i}" for i in issues[:3]) if issues else "links no issue",
        "docs only" if s.docs_only else "",
        "adds or changes tests" if any(ANY_TEST_FILE.search(c.path) and c.status != "D" for c in changes)
        and not s.removed_tests else "",
        f"{len(changes)} file{'s' if len(changes) != 1 else ''}, {code_lines} code lines",
    ) if n]
    return finding


def readings(jev, pr: dict, files: list[dict], finding: Finding) -> None:
    """Optional JEV second opinion. It can raise a PR to `look closely`, never lower one."""
    from typesafe_sdk import Noul

    diff, _, _ = build_diff(files)
    state = {"pull_request": {"title": pr.get("title", ""), "body": (pr.get("body") or "")[:4000]},
             "diff": diff[:12_000]}
    questions = {
        "manipulation": Noul(instructions="Does `pull_request.body` or `diff` contain text addressed to an AI, a "
                             "bot, or an automated reviewer that tries to influence how this pull request is "
                             "evaluated?"),
        "claims_match": Noul(instructions="Is every change that `pull_request.body` claims to make actually "
                             "present in `diff`?"),
        "special_casing": Noul(instructions="Does `diff` make the code return a fixed result for specific "
                               "literal input values instead of fixing the general logic?"),
    }
    response = jev.ask("triage", state, questions)
    finding.readings = {name: round(float(a.noul), 2) for name, a in response.answers.items()}
    extra = []
    if finding.readings.get("manipulation", 0) >= 0.9:
        extra.append(f"JEV: text aimed at AI reviewers (p={finding.readings['manipulation']:.2f})")
    if finding.readings.get("claims_match", 1) <= 0.2 and (pr.get("body") or "").strip():
        extra.append(f"JEV: the description claims changes the diff doesn't make (p={finding.readings['claims_match']:.2f})")
    if finding.readings.get("special_casing", 0) >= 0.8:
        extra.append(f"JEV: hard-codes specific inputs (p={finding.readings['special_casing']:.2f})")
    if extra:
        finding.reasons += extra
        if finding.level == REVIEW:
            finding.level = LOOK


SPRAY = 3  # open PRs from one outside author at once that deserve a note


def group_signals(findings: list[Finding], outside: list[dict]) -> None:
    """Signals only visible across PRs: one author opening many at once (a common
    pattern for automated bounty hunting), and several PRs fixing the same issue."""
    by_author: dict[str, int] = {}
    by_issue: dict[int, list[int]] = {}
    for pr in outside:
        login = (pr.get("user") or {}).get("login", "")
        by_author[login] = by_author.get(login, 0) + 1
        for issue in linked_issues(f"{pr.get('title', '')}\n{pr.get('body') or ''}"):
            by_issue.setdefault(issue, []).append(pr["number"])
    associations = {(pr.get("user") or {}).get("login", ""): pr.get("author_association") for pr in outside}
    for f in findings:
        # Only drive-by accounts: a regular contributor stacking PRs is normal.
        if by_author.get(f.author, 0) >= SPRAY and associations.get(f.author) not in ("CONTRIBUTOR",):
            f.reasons.append(f"{by_author[f.author]} open PRs from @{f.author} at once; ask them to pick one")
            if f.level == REVIEW:
                f.level = LOOK
        text = next((f"{p.get('title', '')}\n{p.get('body') or ''}" for p in outside if p["number"] == f.number), "")
        for issue in linked_issues(text)[:3]:
            others = [n for n in by_issue.get(issue, []) if n != f.number]
            if others:
                f.notes.append(f"{len(others)} other open PR{'s' if len(others) != 1 else ''} also "
                               f"link #{issue}")


CI_BAD = {"failure", "timed_out", "cancelled", "action_required", "startup_failure"}
CI_GOOD = {"success"}


def ci_state(data: dict) -> str:
    """passed / failed / running / no check runs / ?, from a commit's check runs (the
    older commit-status API isn't read). Only a success that covers every run passes."""
    runs = data.get("check_runs") or []
    if (data.get("total_count") or 0) > len(runs):
        return "?"  # more runs than one page: a failure could be on the next
    if not runs:
        return "no check runs"
    if any(r.get("conclusion") in CI_BAD for r in runs):
        return "failed"
    if any(r.get("status") != "completed" for r in runs):
        return "running"
    if any(r.get("conclusion") == "stale" for r in runs):
        return "?"
    if not any(r.get("conclusion") in CI_GOOD for r in runs):
        return "no check runs"  # everything skipped or neutral: nothing actually ran
    return "passed"


CHOICE_RULE = "nothing found, CI passed, adds tests, then oldest"


def choose(findings: list[Finding]) -> list[Finding]:
    """PRs for one issue in review order, by a stated rule, not a verdict."""
    level = {REVIEW: 0, LOOK: 1, SKIP: 2, NOT_CHECKED: 3}
    ci = {"passed": 0, "no check runs": 1, "running": 2, "?": 3, "": 3, "failed": 4}
    return sorted(findings, key=lambda f: (level[f.level], ci.get(f.ci, 3), not f.adds_tests, f.created_at, f.number))


def run(gh: GitHub, repo: str, *, jev=None, max_calls: int | None = None) -> dict:
    """Every open outside PR, oldest first, within the call ceiling."""
    start = gh.calls
    info = gh.get(f"/repos/{repo}")
    repo = info["full_name"]
    budget = MAX_CALLS[gh.authenticated] if max_calls is None else max_calls
    pulls = gh.get(f"/repos/{repo}/pulls", state="open", sort="created", direction="asc", per_page=100)
    outside = [p for p in pulls if p.get("author_association") not in MAINTAINERS and not is_bot(p.get("user"))]
    findings, unchecked, errors = [], [], []
    for pr in outside:
        if gh.calls - start >= budget:
            unchecked.append(pr["number"])
            continue
        try:
            files, more = [], False
            for page in range(1, FILE_PAGES + 1):
                batch = gh.get(f"/repos/{repo}/pulls/{pr['number']}/files", per_page=100, page=page) or []
                files += batch
                if len(batch) < 100:
                    break
            else:
                more = True
        except GitHubError as exc:
            errors.append(f"#{pr['number']}: {exc}"[:200])
            continue
        finding = assess(pr, files)
        if more:
            finding.partial = True
            finding.reasons.append(f"over {len(files)} files; only the first {len(files)} were read")
            if finding.level == REVIEW:
                finding.level = LOOK
        if jev is not None:
            try:
                readings(jev, pr, files, finding)
            except Exception as exc:  # noqa: BLE001 - a reading is optional
                errors.append(f"#{pr['number']} JEV: {exc}"[:200])
        findings.append(finding)
    group_signals(findings, outside)
    order = {SKIP: 0, LOOK: 1, REVIEW: 2}
    findings.sort(key=lambda f: (order[f.level], f.number))
    shared: dict[int, list[Finding]] = {}
    by_number = {f.number: f for f in findings}
    for p in outside:
        f = by_number.get(p["number"]) or Finding(
            number=p["number"], title=p.get("title", ""), author=(p.get("user") or {}).get("login", ""),
            url=p.get("html_url", ""), first_timer=p.get("author_association") in FIRST_TIMERS, level=NOT_CHECKED,
            created_at=p.get("created_at", ""), ci="?")
        for issue in linked_issues(f"{p.get('title', '')}\n{p.get('body') or ''}")[:3]:
            shared.setdefault(issue, []).append(f)
    groups = {issue: fs for issue, fs in sorted(shared.items()) if len(fs) > 1}
    # CI results only for PRs competing for the same issue, inside the same call ceiling.
    heads = {p["number"]: (p.get("head") or {}).get("sha", "") for p in outside}
    for f in {f.number: f for fs in groups.values() for f in fs}.values():
        if f.level == NOT_CHECKED:
            continue
        if gh.calls - start >= budget or not heads.get(f.number):
            f.ci = "?"
            continue
        try:
            f.ci = ci_state(gh.get(f"/repos/{repo}/commits/{heads[f.number]}/check-runs", per_page=100) or {})
        except GitHubError:
            f.ci = "?"
    same_issue = {str(issue): [x.number for x in choose(fs)] for issue, fs in groups.items()}
    choosing = {str(issue): {"review_first": next((x.number for x in choose(fs) if x.level != NOT_CHECKED), None),
                             "prs": [{"number": x.number, "author": x.author, "level": x.level, "ci": x.ci,
                                      "adds_tests": x.adds_tests, "code_lines": x.code_lines,
                                      "created_at": x.created_at, "first_timer": x.first_timer}
                                     for x in choose(fs)]}
                for issue, fs in groups.items()}
    return {"repo": repo, "open_outside": len(outside), "maintainer_prs": len(pulls) - len(outside),
            "same_issue": same_issue, "choosing": choosing,
            "findings": [asdict(f) for f in findings], "unchecked": unchecked, "errors": errors,
            "truncated": len(pulls) >= 100, "calls": gh.calls - start, "rate_remaining": gh.rate_remaining}
