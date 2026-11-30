"""Starter files for `linus ready --draft DIR`: short, specific to the repo, and
filled from what Linus read (the real test command, the install line, your
reply promise), never written by a model.

The rules are strict because these files go out under the maintainer's name:
- a file is drafted only if GitHub doesn't have it and DIR doesn't either;
- nothing is ever overwritten (files are opened with mode "x");
- if DIR is inside a git clone, the clone's origin must be the repo checked;
- no HTTP calls, no git add/commit/push. The maintainer reviews and commits.

No LICENSE or code of conduct is drafted: GitHub's license picker fills in the
year and holder and is recognised by its license detector, and legal text
from a tool reads like legal advice.
"""

import re
import subprocess
import tomllib
from pathlib import Path

from linus import launchpad, testcmd

TODO_TEST = "TODO(you): the command that runs your tests"
TODO_INSTALL = "TODO(you): how to install"
TEST_EXTRAS = ("test", "tests", "testing", "dev")

CONTRIBUTING = """# Contributing to {name}

Thanks for helping. This page covers what you need for a first pull request.

## Set up

    git clone https://github.com/{repo}.git
    cd {name}
    {install_command}

## Run the tests

    {test_command}

Run them before you open a pull request. {ci_line}

## Making a change

- For anything bigger than a typo, open an issue first so we can agree on the approach.
- Comment on the issue before you start, so two people don't fix the same thing. If someone already has, pick another.
- Keep one change per pull request, and add or update a test for it.
- Fill in the pull request template, including how you tested.

## Using AI tools

You may use AI tools. If you do:
- Say so in the pull request, and what you used them for.
- Run the code yourself and be ready to explain every line you submit.
- Issues labelled `good first issue` are for people learning the project; please do those yourself.

## Response time

We aim to reply to new issues and pull requests within {promise_text}. If you've heard nothing by then, a polite ping is welcome.
"""

PR_TEMPLATE = """## What this changes

## Linked issue
Fixes #

## How I tested it
<!-- The command you ran and what it printed, e.g. `{test_command}` -->

## AI use
- [ ] I did not use AI tools for this change
- [ ] I used AI tools for: ______ (I ran and reviewed every line)
"""

BUG_REPORT = """---
name: Bug report
about: Something doesn't work as documented
labels: bug
---

## What happened

## What you expected

## How to reproduce
1.

## Versions
- {name} version:
- {runtime} version:
- OS:
"""

SECURITY = """# Security policy

Please don't report security problems in public issues.

{pvr_line}

You'll get a reply within {promise_text}. Once a fix is released we'll credit you, unless you'd rather not be named.
"""

WORKFLOW = """name: tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: {install_command} pytest
      - run: {test_command}
"""

GOOD_FIRST_ISSUE = """---
name: Good first issue
about: A small, well-scoped task for someone new to the project
labels: good first issue
---

{gfi_body}"""

TEMPLATES = {
    "CONTRIBUTING.md": CONTRIBUTING,
    ".github/pull_request_template.md": PR_TEMPLATE,
    ".github/ISSUE_TEMPLATE/bug_report.md": BUG_REPORT,
    ".github/ISSUE_TEMPLATE/good_first_issue.md": GOOD_FIRST_ISSUE,
    "SECURITY.md": SECURITY,
    ".github/workflows/tests.yml": WORKFLOW,
}

ORIGIN = re.compile(r"^(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                    r"([^/\s]+/[^/\s]+?)(?:\.git)?/?$", re.I)


class DraftError(Exception):
    """DIR can't be used for drafts; nothing was written."""


def install_command(files: dict[str, str], paths: list[str], eco: str | None = "python") -> str:
    """How a contributor installs the project for development, from its own files."""
    if eco == "node":
        runner = testcmd.node_runner(paths)
        return "npm ci" if runner == "npm" and "package-lock.json" in paths else f"{runner} install"
    if eco == "rust":
        return "cargo build"
    if eco == "go":
        return "go mod download"
    if "pyproject.toml" in files:
        try:
            data = tomllib.loads(files["pyproject.toml"])
        except (tomllib.TOMLDecodeError, RecursionError):
            data = {}
        extras = (data.get("project") or {}).get("optional-dependencies") or {}
        groups = data.get("dependency-groups") or {}
        for name in TEST_EXTRAS:
            if name in extras:
                return f'pip install -e ".[{name}]"'
        for name in TEST_EXTRAS:
            if name in groups:  # PEP 735 groups aren't extras: pip 25.1+ installs them with --group
                return f"pip install -e . --group {name}"
        return "pip install -e ."
    if "pyproject.toml" in paths:
        return "pip install -e ."
    if "requirements.txt" in paths:
        return "pip install -r requirements.txt"
    return TODO_INSTALL


def render(snap: launchpad.Snapshot, report: launchpad.Report) -> dict[str, str]:
    """The starter files this repo is missing on GitHub: {path: text}."""
    if "tree" in snap.unknown:
        return {}  # without the file list Linus can't tell what's missing
    name = snap.repo.split("/")[-1]
    eco = launchpad.ecosystem(snap)
    cmd = testcmd.detect(snap.paths, snap.files, snap.workflows, eco)
    install = install_command(snap.files, snap.paths, eco)
    ci = report.check("ci")
    fields = {
        "name": name, "repo": snap.repo, "install_command": install,
        "test_command": cmd.command if cmd and _plain(cmd.command) else TODO_TEST,
        "promise_text": launchpad.promise_text(report.promise_hours),
        "runtime": {"python": "Python", "node": "Node", "rust": "Rust", "go": "Go"}.get(eco or "", "Runtime"),
        "gfi_body": launchpad.gfi_body(snap, cmd),
        "ci_line": "CI runs the same command on every pull request." if ci and ci.outcome == launchpad.PASS else "",
        "pvr_line": (f"Report them privately through GitHub: https://github.com/{snap.repo}/security/advisories/new"
                     if snap.pvr else
                     "TODO(you): add a private contact (an email address), or turn on private vulnerability "
                     "reporting (Settings → Code security) and link "
                     f"https://github.com/{snap.repo}/security/advisories/new here."),
    }
    wanted = []
    if not launchpad.locate(snap, launchpad.CONTRIBUTING_RX)[0]:
        wanted.append("CONTRIBUTING.md")
    issue_t, pr_t = launchpad.templates_present(snap.paths + snap.default_paths)
    if not pr_t:
        wanted.append(".github/pull_request_template.md")
    if not issue_t:
        wanted += [".github/ISSUE_TEMPLATE/bug_report.md", ".github/ISSUE_TEMPLATE/good_first_issue.md"]
    if not launchpad.locate(snap, launchpad.SECURITY_RX)[0]:
        wanted.append("SECURITY.md")
    if (ci and ci.outcome == launchpad.FAIL and eco == "python" and cmd and cmd.tool == "pytest"
            and not install.startswith("TODO")):
        wanted.append(".github/workflows/tests.yml")
    # A path whose folder is a file in the repo (a committed `.github` symlink shows up
    # as a blob) isn't missing: it's something Linus shouldn't write through.
    blobs = set(snap.paths)
    wanted = [p for p in wanted if not any("/".join(p.split("/")[:i]) in blobs for i in range(1, p.count("/") + 1))]
    rendered = {}
    for path in wanted:
        text = TEMPLATES[path]
        for key, value in fields.items():
            text = text.replace("{" + key + "}", value)
        # The CONTRIBUTING line ends in a space when there's no CI line.
        rendered[path] = re.sub(r"[ \t]+\n", "\n", text)
    return rendered


def _plain(command: str) -> bool:
    """A command from the repo that's safe to put in a drafted file: one line, no
    HTML-comment end, no control characters."""
    return not re.search(r"[\x00-\x1f\x7f]|-->", command)


def origin_repo(url: str) -> str | None:
    m = ORIGIN.match(url.strip())
    return m.group(1) if m else None


def check_dir(directory: Path, repo: str) -> None:
    """Refuse DIR if it's inside a clone of some other repo (or one with no origin)."""
    probe = directory
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    top = subprocess.run(["git", "-C", str(probe), "rev-parse", "--show-toplevel"],
                         capture_output=True, text=True)
    if top.returncode != 0:
        return  # not in a git clone: a plain folder is fine
    origin = subprocess.run(["git", "-C", str(probe), "remote", "get-url", "origin"],
                            capture_output=True, text=True)
    found = origin_repo(origin.stdout) if origin.returncode == 0 else None
    if not found:
        raise DraftError(f"{directory} is inside the git clone {top.stdout.strip()}, which has no GitHub origin; "
                         f"use a clone of {repo} or a folder outside any clone")
    if found.lower() != repo.lower():
        raise DraftError(f"{directory} is inside a clone of {found}, not {repo}; use a clone of {repo} or a "
                         "folder outside any clone")


def _through_symlink(directory: Path, rel: str) -> bool:
    current = directory
    for part in Path(rel).parts[:-1]:
        current = current / part
        if current.is_symlink():
            return True
    return False


def write(directory: Path, rendered: dict[str, str], repo: str) -> tuple[list[str], list[str]]:
    """Write the drafts that don't exist yet. Returns (written, skipped)."""
    check_dir(directory, repo)
    written, skipped = [], []
    root = directory.resolve() if directory.exists() else None
    for rel, text in rendered.items():
        path = directory / rel
        # Never follow a symlink out of DIR: check every folder on the way, before and after creating it.
        if _through_symlink(directory, rel):
            skipped.append(rel)
            continue
        if path.exists() or path.is_symlink():
            skipped.append(rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        root = root or directory.resolve()
        if _through_symlink(directory, rel) or not path.parent.resolve().is_relative_to(root):
            skipped.append(rel)
            continue
        try:
            with path.open("x") as fh:
                fh.write(text)
        except FileExistsError:
            skipped.append(rel)
            continue
        written.append(rel)
    return written, skipped


# -- --pr: the same drafts as one commit on a branch, with a draft pull request ----------------

PR_BRANCH = "linus/starter-files"
PR_TITLE = "Add starter files for contributors"
WORKFLOW = ".github/workflows/tests.yml"


class PullRequestError(Exception):
    """The pull request couldn't be opened; nothing half-done was left behind that matters."""


def open_pull_request(gh, snap: launchpad.Snapshot, rendered: dict[str, str]) -> dict:
    """Commit `rendered` to a new branch and open a draft PR, with the caller's
    token (so it's theirs). Returns {"url", "number", "files", "created", "left_out"}.
    If a starter-files PR is already open, returns it instead of opening another."""
    from linus.github import GitHubError

    repo, base = snap.repo, snap.default_branch
    owner = repo.split("/")[0]
    open_prs = gh.get(f"/repos/{repo}/pulls", state="open", head=f"{owner}:{PR_BRANCH}")
    if open_prs:
        pr = open_prs[0]
        return {"url": pr["html_url"], "number": pr["number"], "files": [], "created": False, "left_out": []}
    if "tree" in snap.unknown:
        raise PullRequestError("Linus couldn't list the repo's files, so it can't tell which starter files are "
                               f"missing ({snap.unknown['tree']})")
    if not rendered:
        return {"url": "", "number": None, "files": [], "created": False, "left_out": [], "nothing_to_add": True}
    if snap.empty:
        raise PullRequestError("the repo is empty: push a first commit, then run --pr again")
    if gh.exists(f"/repos/{repo}/git/ref/heads/{PR_BRANCH}"):
        raise PullRequestError(f"a branch named {PR_BRANCH} already exists without an open PR; merge or "
                               "delete it, then run --pr again")
    head = gh.get(f"/repos/{repo}/git/ref/heads/{base}")["object"]["sha"]
    base_tree = gh.get(f"/repos/{repo}/git/commits/{head}")["tree"]["sha"]

    def commit(files: dict[str, str]) -> str:
        tree = gh.post(f"/repos/{repo}/git/trees", {
            "base_tree": base_tree,
            "tree": [{"path": p, "mode": "100644", "type": "blob", "content": t} for p, t in sorted(files.items())],
        })
        made = gh.post(f"/repos/{repo}/git/commits", {
            "message": PR_TITLE + "\n\n" + "\n".join(f"- {p}" for p in sorted(files)),
            "tree": tree["sha"], "parents": [head]})
        gh.post(f"/repos/{repo}/git/refs", {"ref": f"refs/heads/{PR_BRANCH}", "sha": made["sha"]})
        return made["sha"]

    files, left_out = dict(rendered), []
    try:
        commit(files)
    except GitHubError as exc:
        # Adding a workflow needs the token's workflow permission; try once without it.
        if WORKFLOW not in files or exc.status not in (403, 404, 422):
            raise
        files.pop(WORKFLOW)
        if not files:
            raise PullRequestError("your token can't add workflow files; use --draft DIR to get tests.yml") from exc
        commit(files)  # if this fails too, the real error surfaces
        left_out.append(WORKFLOW)
    todo = sorted(p for p, t in files.items() if "TODO(you)" in t)
    body = ["Starter files drafted by `linus ready` from this repo's own commands. Review every file before "
            "merging; nothing here was written by a model.", "", "Files:"]
    body += [f"- `{p}`" for p in sorted(files)]
    if todo:
        body += ["", "Before merging, fill in the `TODO(you)` lines in: " + ", ".join(f"`{p}`" for p in todo)]
    if left_out:
        body += ["", f"Left out: `{WORKFLOW}` (the token can't add workflow files)."]
    request = {"title": PR_TITLE, "head": PR_BRANCH, "base": base, "body": "\n".join(body), "draft": True}
    try:
        try:
            pr = gh.post(f"/repos/{repo}/pulls", request)
        except GitHubError as exc:
            if exc.status != 422 or "draft" not in str(exc).lower():
                raise
            pr = gh.post(f"/repos/{repo}/pulls", request | {"draft": False})  # draft PRs need a paid plan on private repos
    except GitHubError:
        # Don't leave a branch behind that would block the next run.
        try:
            gh.delete(f"/repos/{repo}/git/refs/heads/{PR_BRANCH}")
        except GitHubError:
            pass
        raise
    return {"url": pr.get("html_url", ""), "number": pr["number"], "files": sorted(files), "created": True,
            "left_out": left_out}
