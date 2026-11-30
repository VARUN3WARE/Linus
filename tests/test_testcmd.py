import pytest

from linus.testcmd import TestCommand, detect, is_python

WF = ".github/workflows/ci.yml"


def workflow(run: str) -> str:
    body = "\n".join("          " + line for line in run.splitlines())
    return f"on: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: |\n{body}\n"


def test_multiline_run_skips_install_and_finds_pytest():
    wf = workflow("pip install -e .[test]\nuv run pytest -q")
    assert detect(["pyproject.toml"], {}, {WF: wf}) == TestCommand("uv run pytest -q", "pytest", WF)


def test_pyproject_ini_options_means_pytest():
    files = {"pyproject.toml": '[project]\nname = "w"\n\n[tool.pytest.ini_options]\naddopts = "-q"\n'}
    assert detect(["pyproject.toml"], files, {}) == TestCommand("pytest", "pytest", "pyproject.toml")


def test_pytest_in_dependency_group_means_pytest():
    files = {"pyproject.toml": '[project]\nname = "w"\n\n[dependency-groups]\ndev = [{include-group = "x"}, "PyTest>=8"]\n'}
    assert detect(["pyproject.toml"], files, {}) == TestCommand("pytest", "pytest", "pyproject.toml")


def test_pytest_in_optional_dependencies_means_pytest():
    files = {"pyproject.toml": '[project]\nname = "w"\n[project.optional-dependencies]\nci = ["pytest[testing] ; python_version >= \'3.10\'"]\n'}
    assert detect([], files, {}).source == "pyproject.toml"


def test_pytest_plugin_alone_or_bad_toml_falls_through():
    plugin = {"pyproject.toml": '[project]\nname = "w"\ndependencies = ["pytest-cov"]\n'}
    assert detect(["pyproject.toml"], plugin, {}) is None
    broken = {"pyproject.toml": "[project\n"}
    assert detect(["pyproject.toml", "tests/test_a.py"], broken, {}).source == "tests/test_a.py"


def test_test_file_under_tests_dir():
    assert detect(["tests/test_x.py"], {}, {}) == TestCommand("pytest", "pytest", "tests/test_x.py")


def test_test_file_outside_tests_dir_does_not_count():
    assert detect(["src/test_x.py", "pkg/test/helpers.py"], {}, {}) is None
    assert detect(["pkg/test/thing_test.py"], {}, {}).source == "pkg/test/thing_test.py"


def test_config_file_at_any_depth_first_sorted():
    found = detect(["src/pkg/conftest.py", "app/tox.ini", "tests/test_x.py"], {}, {})
    assert found == TestCommand("pytest", "pytest", "app/tox.ini")


def test_js_only_tree():
    paths = ["package.json", "src/index.js"]
    assert detect(paths, {}, {}) is None
    assert not is_python(paths)
    assert is_python(["setup.py"])
    assert is_python(["sub/pyproject.toml"])
    assert is_python(["scripts/tool.py"])


@pytest.mark.parametrize("run, command, tool", [
    ("tox -e py312", "tox -e py312", "tox"),
    ("make test", "make test", "make"),
    ("nox -s tests", "nox -s tests", "nox"),
    ("hatch run test:cov", "hatch run test:cov", "hatch"),
    ("hatch test", "hatch test", "hatch"),
    ("python -m unittest discover", "python -m unittest discover", "unittest"),
    ("python -m pytest tests", "python -m pytest tests", "pytest"),
    ("poetry run pytest", "poetry run pytest", "pytest"),
    (".venv/bin/pytest -x", ".venv/bin/pytest -x", "pytest"),
    ("pip install -e . && pytest -q", "pytest -q", "pytest"),
    ("uv sync; uv run pytest", "uv run pytest", "pytest"),
    ("cd sub && pytest", "cd sub && pytest", "pytest"),
    ("uv run pytest \\\n  --cov=pkg \\\n  -q", "uv run pytest --cov=pkg -q", "pytest"),
])
def test_ci_commands(run, command, tool):
    assert detect([], {}, {WF: workflow(run)}) == TestCommand(command, tool, WF)


@pytest.mark.parametrize("run", [
    "pip install pytest",
    "python -m pip install tox nox",
    "uv pip install pytest && echo ok",
    "uv add --dev pytest",
    "poetry install --with test",
    "sudo apt-get install -y python3-pytest",
    "# pytest runs later",
    "echo running pytest",
    "rm -rf .tox && cat pytest.ini",
])
def test_ci_lines_that_do_not_run_tests_fall_through(run):
    assert detect(["tests/test_a.py"], {}, {WF: workflow(run)}) == TestCommand("pytest", "pytest", "tests/test_a.py")


def test_workflows_read_in_path_order_and_steps_in_order():
    a = workflow("make lint\ntox -e lint")
    b = workflow("pytest")
    found = detect([], {}, {".github/workflows/z.yml": b, ".github/workflows/a.yaml": a})
    assert found == TestCommand("tox -e lint", "tox", ".github/workflows/a.yaml")


def test_bad_or_odd_workflows_are_ignored():
    workflows = {
        ".github/workflows/a.yml": "jobs: [unclosed",
        ".github/workflows/b.yml": "- just\n- a list\n",
        ".github/workflows/c.yml": "jobs:\n  t:\n    steps:\n      - run: 3\n      - name: no run\n  u: reusable\n",
        ".github/workflows/d.yml": "when: 2001-02-30\n",
    }
    assert detect(["tests/test_a.py"], {}, workflows).source == "tests/test_a.py"


def test_ci_expressions_give_the_plain_tool_command():
    wf = {".github/workflows/t.yml": "jobs:\n  t:\n    steps:\n      - run: uv run tox run -e ${{ matrix.tox }}\n"}
    found = detect(["src/x.py"], {}, wf)
    assert found.command == "tox" and found.tool == "tox"


# -- other ecosystems -------------------------------------------------------------------

import pytest  # noqa: E402


@pytest.mark.parametrize("line, command, tool", [
    ("npm ci && npm test", "npm test", "npm"),
    ("pnpm run test -- --coverage", "pnpm run test -- --coverage", "pnpm"),
    ("npx vitest run", "npx vitest run", "vitest"),
    ("cargo test --all-features", "cargo test --all-features", "cargo"),
    ("go test -race ./...", "go test -race ./...", "go"),
])
def test_ci_lines_from_other_ecosystems(line, command, tool):
    wf = {".github/workflows/ci.yml": f"jobs:\n  t:\n    steps:\n      - run: {line}\n"}
    found = detect(["src/index.ts"], {}, wf)
    assert (found.command, found.tool) == (command, tool)


def test_manifests_from_other_ecosystems():
    pkg = '{"name": "widgets", "scripts": {"test": "vitest run"}}'
    assert detect(["package.json"], {"package.json": pkg}, {}).command == "npm test"
    assert detect(["package.json", "pnpm-lock.yaml"], {"package.json": pkg}, {}).command == "pnpm test"
    placeholder = '{"scripts": {"test": "echo \\"Error: no test specified\\" && exit 1"}}'
    assert detect(["package.json"], {"package.json": placeholder}, {}) is None
    assert detect(["Cargo.toml", "src/lib.rs"], {}, {}).command == "cargo test"
    assert detect(["go.mod", "main.go", "main_test.go"], {}, {}).command == "go test ./..."
    assert detect(["go.mod", "main.go"], {}, {}) is None  # a module with no _test.go files has no tests


def test_ecosystem():
    from linus.testcmd import ecosystem
    assert ecosystem(["package.json", "docs/conf.py"]) == "node"
    assert ecosystem(["pyproject.toml", "package.json"], "TypeScript") == "python"  # Django + React
    assert ecosystem(["Cargo.toml", "pyproject.toml"], "Rust") == "python"           # a maturin extension
    assert ecosystem(["package.json", "Pipfile"], "JavaScript") == "python"
    assert ecosystem(["pyproject.toml", "package.json"]) == "python"
    assert ecosystem(["Cargo.toml"]) == "rust" and ecosystem(["go.mod"]) == "go"
    assert ecosystem(["index.html"]) is None



@pytest.mark.parametrize("line", [
    "yarn add -D jest", "pnpm add -D vitest", "bun add -d jest", "pnpm --filter jest-preset build",
    "npx jest-codemods", "cargo test --no-run", "go test -c ./pkg", 'printf "go test"',
    "then echo go test; fi", "make build # npm test",
])
def test_lines_that_dont_run_tests(line):
    wf = {".github/workflows/ci.yml": f"jobs:\n  t:\n    steps:\n      - run: '{line}'\n"}
    assert detect(["src/index.ts"], {}, wf) is None, line


def test_a_python_repos_own_ci_job_wins_over_its_frontend():
    wf = {".github/workflows/ci.yml": "jobs:\n  frontend:\n    steps:\n      - run: npm test\n"
                                      "  backend:\n    steps:\n      - run: pytest -q\n"}
    assert detect(["pyproject.toml"], {}, wf, ecosystem="python").command == "pytest -q"
    assert detect(["pyproject.toml"], {}, wf).command == "npm test"  # no ecosystem given: first line


def test_test_colon_scripts_count():
    pkg = '{"scripts": {"test:unit": "vitest run", "build": "tsc"}}'
    assert detect(["package.json", "yarn.lock"], {"package.json": pkg}, {}).command == "yarn run test:unit"
