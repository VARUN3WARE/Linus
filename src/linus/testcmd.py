"""Which command runs a repo's tests, worked out from what's on GitHub.

The repo's own CI is the best witness: the first test-running line in its
workflows is what its maintainers actually run. Without one, pytest config or a
pytest dependency in pyproject.toml, then pytest/tox config files or test files
under a tests/ folder, mean plain `pytest`. Then other ecosystems' manifests:
a real "test" script in package.json, a Cargo.toml, a go.mod.

Pure: callers fetch the tree, files and workflows; nothing here does I/O.
"""

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass

import yaml

# Not after a word char, `.` or `-` and not before a word char or `.`, so
# `rm -rf .tox`, `cat pytest.ini` and `my-pytest` don't count as running tests.
TEST_RUN = re.compile(
    r"(?<![\w.-])(pytest|tox|nox|make tests?|hatch (?:run )?test|python3? -m unittest"
    r"|(?:npm|pnpm|yarn|bun) (?:run )?test|npx (?:jest|vitest)(?!-)|jest(?!-)|vitest(?!-)"
    r"|cargo (?:test|nextest run)|go test|deno test)(?![\w.])"
)
# Builds the tests without running them.
NOT_A_RUN = re.compile(r"--no-run\b|(?<!\S)-c(?!\S)")
SHELL_LEAD = re.compile(r"^(then|do|else|time)\s+")
# Which CI tools belong to which ecosystem: a Python repo's pytest job beats its frontend's npm test.
TOOLS = {"python": {"pytest", "tox", "nox", "hatch", "unittest", "make"},
         "node": {"npm", "pnpm", "yarn", "bun", "jest", "vitest", "deno", "make"},
         "rust": {"cargo", "make"}, "go": {"go", "make"}}
PYTHON_MANIFESTS = ("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "Pipfile")
# Installing a test tool mentions it without running it.
INSTALLER = re.compile(
    r"^(sudo\s+)?(pip3?\s+install|python3?\s+-m\s+pip\s+install|uv\s+pip\s+install|uv\s+add|uv\s+sync"
    r"|poetry\s+install|conda\s+install|pipx\s+install|apt(-get)?\s"
    r"|(npm|pnpm|bun)\s+(ci|install|i|add)\b|yarn\s+add\b|yarn(\s+install)?\s*($|&&|;)|cargo\s+(build|fetch)\b"
    r"|go\s+mod\s+download)"
)
NPM_PLACEHOLDER = "no test specified"  # `npm init`'s default test script, which only fails
CONFIG_FILES = ("pytest.ini", "tox.ini", "setup.cfg", "conftest.py")
TEST_FILE = re.compile(r"^(test_.*|.*_test)\.py$")


@dataclass(frozen=True)
class TestCommand:
    __test__ = False  # not a test class, despite the name

    command: str  # e.g. "uv run pytest -q"
    tool: str  # pytest, tox, nox, make, hatch, unittest, npm, pnpm, yarn, bun, jest, vitest, cargo, go, deno
    source: str  # a workflow path, "pyproject.toml", or the file that gave it away


def is_python(paths: Iterable[str]) -> bool:
    return any(p.endswith(".py") or p.rsplit("/", 1)[-1] in ("pyproject.toml", "setup.py") for p in paths)


def ecosystem(paths: Iterable[str], language: str | None = None) -> str | None:
    """python, node, rust or go. Python packaging (or GitHub calling it Python) always
    means python, so a Django app with a React frontend, or a Rust extension built
    with maturin, keeps its Python checks. Otherwise the root manifests decide, with
    GitHub's language to break ties."""
    top = set(paths)
    if language == "Python" or any(m in top for m in PYTHON_MANIFESTS):
        return "python"
    found = [eco for eco, marker in (("node", "package.json"), ("rust", "Cargo.toml"), ("go", "go.mod"))
             if marker in top]
    by_language = {"JavaScript": "node", "TypeScript": "node", "Rust": "rust", "Go": "go"}
    if language in by_language and (by_language[language] in found or not found):
        return by_language[language]
    return found[0] if found else ("python" if is_python(top) else None)


def detect(paths: Iterable[str], files: dict[str, str], workflows: dict[str, str],
           ecosystem: str | None = None) -> TestCommand | None:
    """The repo's test command from its CI (preferring its own ecosystem's tools), else
    pyproject.toml, else its tree, else other ecosystems' manifests."""
    hits = _from_ci(workflows)
    if hits:
        own = [h for h in hits if h.tool in TOOLS.get(ecosystem or "", set())]
        return (own or hits)[0]
    if "pyproject.toml" in files and _pyproject_uses_pytest(files["pyproject.toml"]):
        return TestCommand("pytest", "pytest", "pyproject.toml")
    paths = sorted(paths)
    for path in paths:
        if path.rsplit("/", 1)[-1] in CONFIG_FILES:
            return TestCommand("pytest", "pytest", path)
    for path in paths:
        *dirs, name = path.split("/")
        if TEST_FILE.match(name) and {"test", "tests"} & set(dirs):
            return TestCommand("pytest", "pytest", path)
    if "package.json" in files and (script := _npm_test_script(files["package.json"])):
        runner = node_runner(paths)
        command = (f"{runner} run {script}" if script != "test" or runner == "bun"
                   else f"{runner} test")
        return TestCommand(command, runner, "package.json")
    if "Cargo.toml" in paths:
        return TestCommand("cargo test", "cargo", "Cargo.toml")  # Rust tests can live inline, in any file
    if "go.mod" in paths and any(p.endswith("_test.go") for p in paths):
        return TestCommand("go test ./...", "go", "go.mod")
    return None


def node_runner(paths: Iterable[str]) -> str:
    """npm, pnpm, yarn or bun, from the lockfile at the root."""
    top = set(paths)
    return ("pnpm" if "pnpm-lock.yaml" in top else "yarn" if "yarn.lock" in top
            else "bun" if {"bun.lockb", "bun.lock"} & top else "npm")


def _npm_test_script(text: str) -> str | None:
    import json

    try:
        scripts = json.loads(text).get("scripts") or {}
    except (ValueError, AttributeError, RecursionError):
        return None
    if not isinstance(scripts, dict):
        return None

    def real(name: str) -> bool:
        value = scripts.get(name)
        return isinstance(value, str) and bool(value.strip()) and NPM_PLACEHOLDER not in value

    if real("test"):
        return "test"
    # No plain "test", but "test:unit" and friends are still how the tests run.
    return next((name for name in sorted(scripts) if name.startswith("test") and real(name)), None)


PLAIN = {"pytest": "pytest", "tox": "tox", "nox": "nox", "make": "make test", "hatch": "hatch test",
         "unittest": "python -m unittest", "npm": "npm test", "pnpm": "pnpm test", "yarn": "yarn test",
         "bun": "bun test", "npx": "npx jest", "jest": "npx jest", "vitest": "npx vitest", "cargo": "cargo test",
         "go": "go test ./...", "deno": "deno test"}


def _from_ci(workflows: dict[str, str]) -> list[TestCommand]:
    """Every test-running line in the workflows, in order."""
    hits = []
    for path in sorted(workflows):
        try:
            doc = yaml.safe_load(workflows[path])
        except (yaml.YAMLError, ValueError, RecursionError):  # ValueError: e.g. an impossible date
            continue
        jobs = doc.get("jobs") if isinstance(doc, dict) else None
        for job in jobs.values() if isinstance(jobs, dict) else ():
            steps = job.get("steps") if isinstance(job, dict) else None
            for step in steps if isinstance(steps, list) else ():
                run = step.get("run") if isinstance(step, dict) else None
                for line in _run_lines(run) if isinstance(run, str) else ():
                    hit = _test_line(line)
                    if hit:
                        # `tox -e ${{ matrix.env }}` only works inside CI: show the tool's plain form.
                        command = PLAIN[hit[1]] if "${{" in hit[0] else hit[0]
                        hits.append(TestCommand(command, hit[1], path))
    return hits


def _run_lines(run: str) -> list[str]:
    """A step's shell lines, with `\\` continuations joined so the command is whole."""
    lines, pending = [], ""
    for raw in run.splitlines():
        line = raw.strip()
        if line.endswith("\\"):
            pending += line[:-1].rstrip() + " "
            continue
        lines.append((pending + line).strip())
        pending = ""
    return lines + ([pending.strip()] if pending else [])


def _test_line(line: str) -> tuple[str, str] | None:
    """(command, tool) if this line runs tests rather than installing a test tool."""
    if line.startswith(("#", "echo ", "printf ")):
        return None
    line = re.sub(r"\s+#.*$", "", line)  # a trailing comment runs nothing
    while INSTALLER.match(line):
        # `pip install -e . && pytest` still runs pytest once the install is done
        parts = re.split(r"&&|;", line, maxsplit=1)
        if len(parts) == 1:
            return None
        line = parts[1].strip()
    # Each shell segment on its own: `then echo go test; fi` only prints.
    for segment in re.split(r"&&|\|\||;|\|", line):
        segment = SHELL_LEAD.sub("", segment.strip())
        if segment.startswith(("echo ", "printf ", "#")) or INSTALLER.match(segment):
            continue
        m = TEST_RUN.search(segment)
        if not m or NOT_A_RUN.search(segment[m.end():]):
            continue
        word = m.group(1)
        if "unittest" in word:
            return line, "unittest"
        return line, word.split()[1] if word.startswith("npx ") else word.split()[0]
    return None


def _pyproject_uses_pytest(text: str) -> bool:
    try:
        data = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, RecursionError):
        return False
    if "pytest" in _table(data, "tool"):
        return True  # [tool.pytest.ini_options], or pytest 9's native [tool.pytest]
    project = _table(data, "project")
    groups = [project.get("dependencies"), *_table(project, "optional-dependencies").values(),
              *_table(data, "dependency-groups").values()]
    return any(_name(req) == "pytest" for reqs in groups if isinstance(reqs, list)
               for req in reqs if isinstance(req, str))  # skips {include-group = ...}


def _table(data: dict, key: str) -> dict:
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def _name(requirement: str) -> str:
    name = re.split(r"[\s\[<>=!~;@]", requirement.strip(), maxsplit=1)[0]
    return re.sub(r"[-_.]+", "-", name).lower()
