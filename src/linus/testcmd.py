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
    r"|(?:npm|pnpm|yarn|bun) (?:run )?test|npx (?:jest|vitest)|jest|vitest|cargo (?:test|nextest run)"
    r"|go test|deno test)(?![\w.])"
)
# Installing a test tool mentions it without running it.
INSTALLER = re.compile(
    r"^(sudo\s+)?(pip3?\s+install|python3?\s+-m\s+pip\s+install|uv\s+pip\s+install|uv\s+add|uv\s+sync"
    r"|poetry\s+install|conda\s+install|pipx\s+install|apt(-get)?\s"
    r"|npm\s+(ci|install|i)\b|pnpm\s+install|yarn(\s+install)?\s*($|&&|;)|bun\s+install|cargo\s+(build|fetch)\b"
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
    """python, node, rust or go, from the repo's manifests (GitHub's language breaks ties)."""
    top = set(paths)
    found = [eco for eco, markers in (("python", ("pyproject.toml", "setup.py", "setup.cfg", "requirements.txt")),
                                      ("node", ("package.json",)), ("rust", ("Cargo.toml",)), ("go", ("go.mod",)))
             if any(m in top for m in markers)]
    by_language = {"Python": "python", "JavaScript": "node", "TypeScript": "node", "Rust": "rust", "Go": "go"}
    if language in by_language and (by_language[language] in found or not found):
        return by_language[language]
    return found[0] if found else ("python" if is_python(top) else None)


def detect(paths: Iterable[str], files: dict[str, str], workflows: dict[str, str]) -> TestCommand | None:
    """The repo's test command from its CI, else pyproject.toml, else its tree."""
    found = _from_ci(workflows)
    if found:
        return found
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
        runner = ("pnpm" if "pnpm-lock.yaml" in paths else "yarn" if "yarn.lock" in paths
                  else "bun" if {"bun.lockb", "bun.lock"} & set(paths) else "npm")
        return TestCommand("bun run test" if runner == "bun" else f"{runner} test", runner, "package.json")
    if "Cargo.toml" in paths:
        return TestCommand("cargo test", "cargo", "Cargo.toml")
    if "go.mod" in paths:
        return TestCommand("go test ./...", "go", "go.mod")
    return None


def _npm_test_script(text: str) -> str | None:
    import json

    try:
        script = (json.loads(text).get("scripts") or {}).get("test")
    except (ValueError, AttributeError):
        return None
    return script if isinstance(script, str) and script.strip() and NPM_PLACEHOLDER not in script else None


PLAIN = {"pytest": "pytest", "tox": "tox", "nox": "nox", "make": "make test", "hatch": "hatch test",
         "unittest": "python -m unittest", "npm": "npm test", "pnpm": "pnpm test", "yarn": "yarn test",
         "bun": "bun test", "npx": "npx jest", "jest": "npx jest", "vitest": "npx vitest", "cargo": "cargo test",
         "go": "go test ./...", "deno": "deno test"}


def _from_ci(workflows: dict[str, str]) -> TestCommand | None:
    for path in sorted(workflows):
        try:
            doc = yaml.safe_load(workflows[path])
        except (yaml.YAMLError, ValueError):  # ValueError: e.g. an impossible date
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
                        return TestCommand(command, hit[1], path)
    return None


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
    if line.startswith(("#", "echo ")):
        return None
    while INSTALLER.match(line):
        # `pip install -e . && pytest` still runs pytest once the install is done
        parts = re.split(r"&&|;", line, maxsplit=1)
        if len(parts) == 1:
            return None
        line = parts[1].strip()
    m = TEST_RUN.search(line)
    if not m:
        return None
    word = m.group(1)
    if "unittest" in word:
        return line, "unittest"
    return line, word.split()[1] if word.startswith("npx ") else word.split()[0]


def _pyproject_uses_pytest(text: str) -> bool:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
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
