# Linus Launchpad: CEO decision and build spec

# PART 1: Decision memo

## The decision

Tonight we ship **Launchpad as one new read-only command, `linus ready OWNER/REPO`**. It is the front door for a first-time maintainer. It follows the path a stranger takes through the repo (find it, be allowed to use it, run it, contribute to it, get an answer) and grades nothing.

- Every check ends in one of three outcomes. ✓ says how it was established, ✗ comes with one concrete fix, and ? gives the reason it couldn't be checked.
- The output leads with **one next step**. People waiting past the maintainer's own response promise come first, then a missing license, then the remaining ✗ in a fixed order.
- It needs no token for a public repo, and no Docker or model keys. It sends only GET requests and writes only under `.linus/`.
- `--draft DIR` renders short, repo-specific starter files from repo facts (the real test command, install line and promise). The user reviews and commits them under their own name. Linus never commits, pushes or posts.
- JEV readings are optional annotations and never change an outcome.
- `--verify`, which runs the test suite in the sandbox, is specified in full but sits behind the cut line tonight.
- The link to the bounty product is a single line. Once an outside contributor has a merged PR, `ready` points to `linus init`, and it warns if `bounty` sits on a `good first issue`.

## Which arguments won and which lost

**One new verb, not `init --fresh` plus `doctor --launch`.** Both debaters argued for this and they are right. `init` writes labels and builds Docker images. `doctor` answers "is Linus working?". A beginner's first contact has to be read-only and need nothing installed.

**Won, AI designer:**
- **Three outcomes, each ✓ saying how.** This is the only real defence against the "health theatre" the judge warned about.
- **Only OWNER, MEMBER or COLLABORATOR comments or reviews count as a reply.** A stranger's "+1" must not hide the person most at risk of leaving. Lever 2's evidence is about *who* answers.
- **One expanded next step, two more as one-liners.**
- **Evidence tags and a copy-honesty test.**
- **No generated LICENSE or code-of-conduct text.** GitHub's "Choose a license template" fills in the year and holder, commits under the user's identity and is recognised by GitHub's license detector. Generating legal text gains us nothing and risks looking like legal advice. This overrules the PM's `--license`.

**Won, project manager:**
- **People waiting past the promise outrank every file check.** Both debaters agreed on this by round 2.
- **A declared promise (default 72h, labelled as a default), stored in `ready.json`.** `repos.register` overwrites `repo.json`, and `manage.overview` would push close instructions onto a repo that has no contributors.
- **CI and release checks**, ranked low.
- **An explicit `--draft DIR` with an origin check**, instead of silently detecting a clone.
- **The bounty-on-good-first-issue warning.**

**Overruled, both of them:**
- **No stage ladder.** In round 2 the PM dropped it and the designer kept it. "Draft / Ready to try / …" is a composite grade under another name, and the do-not-build list rules those out. Per-gate counts already show progress. The one thing worth keeping from the ladder is the "ready to reward" bridge, and it stays as a conditional line.
- **`--verify` is a stretch goal.** The PM is right that it is what makes this Linus rather than another linter. The designer is right about the failure mode: before `linus init` builds an image with the repo's dependencies, tests fail with ImportError, and a false ✗ on day 0 does more damage than a missing row. Tonight that row reads "? tests not run by Linus". It becomes the centre of the 30-day plan.

**Other calls:**
- **CONTRIBUTING timing:** we adopt the judge's resolution. On day 0 the repo gets a short, repo-specific, machine-checked file, never boilerplate.
- **No money on good first issues:** tonight this is a warning. In 30 days it becomes a default in the starter bounty rules, which the maintainer can change, because the maintainer owns the money.

## What we are deliberately not doing

- No writes to GitHub of any kind: no PRs, topics, settings or labels.
- No auto-posting, no DMs, and nothing that touches stars or engagement.
- No READMEs, licenses, codes of conduct or grant text written by a model.
- No composite score, percentage or "health" number.
- No money on good first issues and no PR-count incentives.
- No running README quickstart blocks with network access tonight. Network access for untrusted code is a security decision, not a four-hour task.
- No launch, traffic or funding features until the core loop is proven.
- No telemetry.

## Roadmap after tonight

**30 days**
- `--verify` generally available, writing a readiness receipt that `linus receipt` can re-run.
- README quickstart blocks run in a separate install sandbox with network access, timeouts and a first-class "not verifiable" outcome.
- `ready --pr`: drafts delivered as a branch plus a PR, behind an explicit flag and under the user's token.
- Cold-start defaults in the starter `bounty.yml`, enforced in `close`: nothing paid on good first issues, and a contributor's first paid PR requires an earlier merged, unpaid one.
- Dogfood on 10–15 young Python repos.

**60 days**
- Good-first-issue scoring, plus 3–5 drafted candidates for the human to edit and post.
- A read-only `linus triage` that applies the existing slop gate as *recommendations*.
- A weekly pulse: first-timers, returning contributors, and p50/p90 time to the first maintainer reply.
- A release nudge.
- Contributor credits from the ledger, with consent.
- PR-cap advice, only once spam has been observed.

**90 days**
- `ready --launch`: channel eligibility dates and draft linting. It never posts.
- A funding evidence packet and a dated `programs.yml`, but only if someone owns the 90-day refresh.
- Scorecard results read and explained.
- Guidance on org vs personal accounts.
- JS and Rust test detection.

## How we will know it works

- **Ship gate tonight:**
  - the acceptance checklist below passes;
  - a run makes at most 25 calls without a token and at most 35 with one;
  - a run takes under 30 seconds with no keys.
- **Accuracy (dogfood eval):**
  - 0 false ✗ on 10 well-run small Python repos;
  - fewer than 10% of findings judged wrong on 10–15 young repos;
  - the first next step judged right on at least 7 of 10.
- **Usefulness, with 3–5 real first-time maintainers:**
  - gates 1–4 go from first run to no ✗ in under 60 minutes of their work;
  - they re-run within 7 days without being prompted.
- **Outcomes at 90 days, for those repos:**
  - first merged outside PR;
  - median time to the first maintainer reply;
  - returning contributors.

  Stars are tracked but are never the headline.

---

# PART 2: Build spec for tonight

## 1. CLI surface

```
uv run linus ready OWNER/REPO [--promise DURATION] [--all] [--json]
                              [--draft DIR] [--verify]
```

Typer command `ready` in `src/linus/cli.py`, under `rich_help_panel="Start your project"`.

| Arg / flag | Default | Meaning |
|---|---|---|
| `OWNER/REPO` | required | Validated with `github.split_repo`; invalid input exits 2. |
| `--promise` | the value saved in `ready.json`, else `72h` | Response promise. Matches `^\s*(\d+)\s*([hd])\s*$`, range 1h–30d, otherwise exit 2 with "use e.g. 72h or 3d". When given, it is saved. When it is the built-in default, the output says "(default; set yours with --promise)". |
| `--all` | off | Prints the full table of checks (gate, id, outcome, how, fix). |
| `--json` | off | Prints only JSON to stdout (`typer.echo(json.dumps(report, indent=2))`), with no rich output. |
| `--draft DIR` | off | Renders starter files into DIR (see §5). Makes no extra HTTP calls. |
| `--verify` | off | **Stretch.** Runs the detected pytest command on a clean checkout in the sandbox (see §7). |

**Exit codes**

| Code | When |
|---|---|
| 0 | The check completed, with or without ✗ findings, a `--verify` failure, or ? outcomes. |
| 1 | The repo can't be read: 404, 401 or 403 on `GET /repos/{r}`, a network failure, or the rate limit hit before the first call. The message reuses `init`'s wording: "Can't open X: … Check the name and that GITHUB_TOKEN can see it." |
| 2 | Invalid input: a bad OWNER/REPO, a bad `--promise`, or `--draft` refused because DIR is a clone of a different repo. Typer's own usage errors also exit 2. |

**Example output (default)**

```
$ uv run linus ready acme/widgets
acme/widgets · main · checked 2026-11-29 14:02 UTC · reply promise: 3 days (default; set yours with --promise)

 Find it             ✓ 5  ✗ 2
 Allowed to use it   ✗ 1
 Can run it          ✓ 2  ✗ 1  ? 1
 Can contribute      ✓ 1  ✗ 4
 Gets an answer      1 person waiting past your promise

Next: reply to @newdev on #12 "Install fails on 3.13"
  Opened 4 days ago, their first issue here, no reply from a maintainer yet.
  Why: newcomers who hear back from a maintainer are more likely to come back. [studies]
  https://github.com/acme/widgets/issues/12

Then: add a license (license) · add an install section to README.md (readme-install)
More: --all · starter files to review: --draft DIR
Model readings skipped (no JEV_API_KEY).
17 API calls, 43 left this hour. No GITHUB_TOKEN: a read-only token raises the limit to 5,000.
```

When an outside contributor has a merged PR and `.linus/repos/<slug>/repo.json` does not exist, add this line:

`You have outside contributors (2 merged PRs). When you want to reward the next ones for verified work: uv run linus init acme/widgets`

**`--json` schema**

```json
{"repo": "...", "default_branch": "main", "checked_at": "ISO8601",
 "promise_hours": 72, "promise_is_default": true,
 "gates": {"find": {"pass": 5, "fail": 2, "unknown": 0}, "...": {}},
 "checks": [{"id": "license", "gate": "use", "outcome": "fail", "how": "...", "why": "...",
             "tag": "fact", "fix": "...", "model_note": null}],
 "waiting": [{"number": 12, "kind": "issue", "title": "...", "author": "newdev",
              "first_timer": true, "url": "...", "created_at": "...", "age_hours": 98.5, "overdue": true}],
 "unchecked": 0, "outside_merged": 0,
 "next": [{"kind": "person|check", "id": "waiting:12|license", "title": "...", "why": "...",
           "tag": "...", "fix": "...", "url": "..."}],
 "calls": 17, "rate_remaining": "43", "verify": null}
```

## 2. Files and modules

**New files**
- `src/linus/launchpad.py`
  - Dataclasses: `Snapshot`, `Check`, `Report`.
  - `gather(gh, repo, *, now, max_item_calls) -> Snapshot` does all the I/O, GET only.
  - `assess(snap, *, promise_hours, now, bounty_labels) -> Report` is pure.
  - `next_steps(checks, waiting) -> list[dict]` is pure.
  - `RANK`, a tuple of check ids.
  - `OSI`, a frozenset.
  - `save(state_dir, report)` and `load(state_dir, repo)` for `ready.json`.
  - `status_lines(state_dir) -> list[str]`.
  - `parse_promise(s) -> int` (hours).
- `src/linus/mdscan.py`: pure Markdown helpers.
  - `headings(text) -> list[(level, title, line)]` handles ATX, setext and `<h1>`.
  - `sections(text) -> dict[title_lower, body]`.
  - `fenced_blocks(text) -> list[(lang, body, line)]`.
  - `has_h1(text)`.
  - `intro_paragraph(text) -> str | None`: the first prose paragraph before the first `## `, at least 8 words. Lines made only of badges, images or links don't count.
  - `relative_links(text) -> list[str]`: Markdown links, images and `<img src>`. Excludes `http(s):`, `mailto:` and `#anchor`, and strips `./`, `?…` and `#…`.
  - `resolve(base_dir, link, paths) -> bool`: a file match, or a directory when any path starts with `dir/`.
- `src/linus/testcmd.py`: `detect(paths, files, workflows) -> TestCommand | None`, where `TestCommand(command: str, tool: str, source: str)` and tool is one of `pytest`, `tox`, `nox`, `make`, `hatch`, `unittest`. Order:
  1. `yaml.safe_load` each workflow, walk `jobs.*.steps[].run`, split multiline runs into lines, and take the first line matching `\b(pytest|tox|nox|make test|hatch (run )?test|python -m unittest)\b`.
  2. pyproject with `[tool.pytest.ini_options]`, or `pytest` in dependencies, test extras or dependency groups: `"pytest"`, source `pyproject.toml`.
  3. Any of `pytest.ini`, `tox.ini`, `setup.cfg`, `conftest.py` in the tree, or any `test_*.py` / `*_test.py` under `tests?/`: `"pytest"`, source = that path.
  4. Otherwise `None`.

  Also `is_python(paths)`: any `.py` file, or a `pyproject.toml` / `setup.py`.
- `src/linus/drafts.py`: `TEMPLATES` (the text in §5), `install_command(files, paths) -> str`, `render(snap, report) -> dict[relpath, text]`, and `write(dir, rendered, repo) -> (written, skipped)`.
- Tests: `tests/test_mdscan.py`, `tests/test_testcmd.py`, `tests/test_launchpad.py`, `tests/test_ready_cli.py`.

**Changes to existing files**
- `src/linus/github.py`: in `GitHub.__init__` set `self.rate_remaining: str | None = None`. In `request()`, after `self.calls += 1`, set `self.rate_remaining = resp.headers.get("x-ratelimit-remaining", self.rate_remaining)`. Nothing else changes.
- `src/linus/cli.py`:
  - Add the `ready` command.
  - Add `_ready_client(settings) -> GitHub`, returning `GitHub(settings.github_token)`. It exists so tests can monkeypatch it.
  - Add `_print_ready(report, all_)`.
  - In `status()`: compute `launchpad.status_lines(settings.state_dir)`. Print them as "Readiness (from `linus ready`)" **before** the `No repos yet` early return. When both lists are empty, print "No repos yet. Starting a project? `uv run linus ready OWNER/REPO`. Paying contributors? `uv run linus init OWNER/REPO`."
  - In `init()`: add one final line: "New to running an open project? `uv run linus ready {repo}` shows what strangers need first."
  - App help: "Starting out? `linus ready OWNER/REPO`. Paying contributors? `linus init OWNER/REPO`."
  - Construct `Jev(settings)` only if `settings.jev_api_key` is set.
- `tests/conftest.py` (additive only):
  - The `rest == ""` response also returns `description`, `topics`, `license` (`{"spdx_id", "name"}` or `None`), `archived` and `html_url` from the repo dict (defaults `""`, `[]`, `None`).
  - New routes:
    - `/readme`: returns `{path, size, content}`; 404 if the repo has no `readme` key.
    - `/releases` and `/tags`: lists from `repo["releases"]` and `repo["tags"]`.
    - `/private-vulnerability-reporting`: `{"enabled": bool}`, or the status in `repo["pvr_status"]` (e.g. 403).
    - `/pulls/(\d+)/reviews`: from `repo["reviews"]`.
  - Issues and comments carry `author_association`, `user.type`, `comments` and `state`.
  - The `/issues` and `/pulls` lists filter on `q["state"]` only when it is `open` or `closed`. A missing item state counts as `open`.
  - Responses set `x-ratelimit-remaining` from `self.remaining` (default 4999).
  - `client(token="tok")` gains a `token` parameter so a test can build `GitHub("")`.

## 3. `gather`: what it fetches (GET only)

| # | Endpoint | Fields used | Calls |
|---|---|---|---|
| 1 | `GET /repos/{r}` | full_name, default_branch, description, topics, license.spdx_id/name, archived, html_url | 1 (failure: exit 1) |
| 2 | `GET /repos/{r}/git/trees/{branch}?recursive=1` (via `repos.tree`) | blob paths | 1 |
| 3 | `GET /repos/{r}/readme` | path, size, content (base64) | 1 |
| 4 | `GET /repos/{r}/contents/{p}` (via `repos.read_file`) | for paths found in the tree: CONTRIBUTING (root, `.github/`, `docs/`; `.md`, `.rst` or `.txt`), CODE_OF_CONDUCT.md, SECURITY.md, AI_POLICY.md, pyproject.toml, and up to 2 `.github/workflows/*.y*ml` (prefer names containing test, ci, python or main) | at most 7 |
| 5 | `GET /repos/{r}/releases?per_page=1`, then `/tags?per_page=1` only if there are no releases | tag_name, published_at / name | 1–2 |
| 6 | `GET /repos/{r}/private-vulnerability-reporting` | enabled; called only if there is no SECURITY file | 0–1 |
| 7 | `GET /repos/{r}/issues?state=open&since=<now−90d>&per_page=100` (one page) | number, title, html_url, body, user.login/type, author_association, labels, comments, created_at, pull_request | 1 |
| 8 | `GET /repos/{r}/pulls?state=closed&per_page=100` (one page) | merged_at, user.login/type, author_association | 1 |
| 9 | For outside items, oldest first: `GET /issues/{n}/comments?per_page=100` (only if `comments > 0`) and, for PRs, `GET /pulls/{n}/reviews?per_page=100` | user.login/type, author_association, state, created_at | at most `max_item_calls`: 20 with a token, 10 without |

The base cost is at most 15 calls, so a run makes at most 35 calls with a token and at most 25 without.

**Error policy.** Every call after #1 goes through `_try(key, fn)`:
- `GitHubError` 401, 403 or 404 records `snap.unknown[key] = reason`.
- Status 0 or 5xx after retries does the same.
- An error whose message mentions a rate limit sets `snap.rate_limited = True`. No further calls are made, and every check that depends on the missing data becomes ?.

**Definitions**
- **Outside author:** `author_association` not in {OWNER, MEMBER, COLLABORATOR}, `user.type != "Bot"`, and the login doesn't end with `[bot]`.
- **First-timer:** `author_association` is FIRST_TIMER, FIRST_TIME_CONTRIBUTOR or NONE.
- **Maintainer reply:** a comment or a non-PENDING review whose `author_association` is OWNER, MEMBER or COLLABORATOR, by someone other than the item's author, who is not a bot.

**`Snapshot` fields:** repo, default_branch, description, topics, license_spdx, license_name, archived, html_url, paths, readme_path, readme_text, readme_size, files (dict), workflows (dict), release (dict | None), tag (str | None), pvr (bool | None), items (list of trimmed open issues and PRs), closed_pulls (trimmed), replies (dict number → trimmed replies), unchecked (list of numbers), unknown (dict), rate_limited, calls, rate_remaining, fetched_at. All of it must be JSON-serialisable so tests can build snapshots from dicts.

## 4. Checks

Outcomes are ✓ pass, ✗ fail and ? unknown. The brief asked for pass/warn/fail; here "warn" is folded into ?, meaning Linus couldn't decide, and a ? is never shown or counted as a failure. All checks are deterministic. Tags are [fact], [studies] and [convention]. If the README is missing, `readme-intro` through `readme-size` are ? ("no README yet"), not ✗. Any check whose input is in `snap.unknown` is ?.

### Gate 1: Find it (`find`)

| id | Inspects | ✓ / ✗ / ? | Why (tag) | Fix offered |
|---|---|---|---|---|
| `description` | repo.description | ✓ non-empty, showing the text / ✗ empty | GitHub's default repository search matches the name, description and topics. [fact] | Repo page → ⚙ next to "About" → one line saying what it does and for whom. |
| `topics` | repo.topics | ✓ at least 1, listed / ✗ none | Same as above. [fact] | Same About panel: add 3–6 topics (language, domain, what it is). |
| `readme` | `/readme` | ✓ path found / ✗ 404 | The README is the first thing a visitor sees on the repo page. [convention] | Create README.md with the skeleton from `readme-intro`. |
| `readme-intro` | readme_text: `has_h1` and `intro_paragraph` | ✓ "H1 'x' and an opening paragraph" / ✗ the missing one / ? for a non-Markdown README | Studies of GitHub READMEs link a clear opening to more use. [studies] | "`# name` then: `name` is a <what> for <who>. It <does X> so you can <Y>." |
| `readme-install` | a section whose heading matches `install|getting started|setup|quick ?start` (case-insensitive) and contains a fenced block | ✓ "## Installation with a `pip install` block" / ✗ | People decide in minutes whether they can try a project; an install block removes the first barrier. [studies] | A heading plus a fenced block holding `drafts.install_command(...)`. |
| `readme-usage` | a section matching `usage|example|quick ?start|how to use|getting started` with a fenced block | ✓ / ✗ | A runnable example shows what the project does faster than prose. [studies] | "## Usage" plus a 3–5 line fenced example. |
| `readme-links` | `mdscan.relative_links`, resolved against the README's directory in `paths` | ✓ "N relative links resolve" (or "no relative links") / ✗ the first 3 broken | Broken images and links make a project look abandoned. [convention] | List the broken targets. |
| `readme-size` | readme.size | ✓ under 512,000 bytes / ✗ | GitHub stops rendering READMEs over 500 KiB. [fact] | Move long content to docs/. |

### Gate 2: Allowed to use it (`use`)

| id | Inspects | ✓ / ✗ / ? | Why (tag) | Fix |
|---|---|---|---|---|
| `license` | repo.license.spdx_id against `OSI` | ✓ "MIT (OSI-approved)" / ✗ null: "no license" / ✗ `NOASSERTION`: "GitHub can't recognise your license file; use an unmodified license text" / ? an id not in `OSI` (e.g. CC0-1.0): "not in Linus's OSI list; check opensource.org/licenses" | Without a license, default copyright applies and nobody may legally use, copy or change the code. [fact] | "Add file → Create new file → name it LICENSE → Choose a license template (GitHub fills in the year and your name). Help choosing: https://choosealicense.com. Linus doesn't pick a license for you." |

`OSI` is a frozenset with the comment `# OSI-approved SPDX ids, checked 2026-11; unknown ids are ?, never ✗`. Members: MIT, MIT-0, Apache-2.0, BSD-2-Clause, BSD-3-Clause, 0BSD, ISC, MPL-2.0, GPL-2.0, GPL-2.0-only, GPL-2.0-or-later, GPL-3.0, GPL-3.0-only, GPL-3.0-or-later, LGPL-2.1, LGPL-2.1-only, LGPL-2.1-or-later, LGPL-3.0, LGPL-3.0-only, LGPL-3.0-or-later, AGPL-3.0, AGPL-3.0-only, AGPL-3.0-or-later, EPL-2.0, EUPL-1.2, BSL-1.0, Zlib, Unlicense, Artistic-2.0, UPL-1.0, OSL-3.0, ECL-2.0, MS-PL, MS-RL, PostgreSQL, NCSA, CDDL-1.0.

### Gate 3: Can run it (`run`)

| id | Inspects | ✓ / ✗ / ? | Why (tag) | Fix |
|---|---|---|---|---|
| `test-command` | `testcmd.detect` | ✓ "`uv run pytest -q` (from .github/workflows/ci.yml)" / ✗ a Python repo with nothing found / ? not Python ("test detection covers Python only for now") | A contributor needs one command that shows their change didn't break anything. [convention] | "Add tests/ with pytest, and `[tool.pytest.ini_options]` with `testpaths = [\"tests\"]` in pyproject.toml." |
| `ci` | workflows | ✓ "ci.yml runs `pytest`" / ✗ "no workflow runs your tests", or "no workflows" / ? workflows unreadable | Automatic checks on every PR show newcomers their change is tested, and speed up your review. [convention] | The `--draft` workflow (§5), or the GitHub "Actions → Python application" starter. |
| `release` | release, else tag | ✓ "release v0.2.0, 12 days ago", or "tag v0.1.0 (no GitHub release)" / ✗ neither | A release tells users which version is safe to depend on; studies link releases to more attention. [studies] | "`git tag v0.1.0 && git push origin v0.1.0`, then Releases → Draft a new release → Generate release notes." |
| `verify` | (§7) | Without `--verify`: ? "tests not run by Linus (add --verify; needs Docker)" | A passing run on a clean checkout proves the documented command works. [convention] | n/a |

### Gate 4: Can contribute (`contribute`)

| id | Inspects | ✓ / ✗ / ? | Why (tag) | Fix |
|---|---|---|---|---|
| `contributing` | the CONTRIBUTING file; the test-command tool word (pytest, tox, nox, `make test`, hatch) or the full command, in a code span or block | ✓ "CONTRIBUTING.md shows how to run `pytest`" / ✓ "present (no test command detected to compare)" / ✗ missing / ✗ "doesn't say how to run the tests; CI uses `pytest -q`" | Few repos have a contributor guide, and "finding a way to start" is the top barrier newcomers report. [studies] | `--draft` CONTRIBUTING.md. |
| `ai-policy` | a heading matching `(?i)^#+ .*\b(AI|LLM|generative|machine[- ]generated|copilot)\b` in CONTRIBUTING, or an AI_POLICY.md / AI-POLICY.md file at root or in `.github/` | ✓ / ✗ | In 2026 many projects set rules for AI-assisted PRs; stating yours up front saves triage time. [convention] | The "Using AI tools" section from the CONTRIBUTING draft. |
| `templates` | `.github/ISSUE_TEMPLATE/*`, or `ISSUE_TEMPLATE.md` at root or in `.github/`; `pull_request_template.md` (any case) at root, `.github/` or `docs/`, or `.github/PULL_REQUEST_TEMPLATE/` | ✓ both / ✗ names the missing one(s) | A study of large projects found issues filed from templates were resolved faster. [studies] | `--draft` templates. |
| `security` | a SECURITY file at root, `.github/` or `docs/`, else pvr | ✓ "SECURITY.md present" or "private vulnerability reporting is on" / ✗ no file and pvr is false / ? no file and pvr unknown ("needs admin access to see") | Gives people a private way to report a hole instead of a public issue; OpenSSF Scorecard checks for it. [convention] | `--draft` SECURITY.md, and Settings → Code security → Private vulnerability reporting → Enable. |
| `placeholders` | the fetched CONTRIBUTING, CODE_OF_CONDUCT and SECURITY: `TODO(you)`, `[INSERT CONTACT METHOD]`, `[INSERT EMAIL ADDRESS]`, `YOUR_EMAIL`, `you@example.com` | ✓ none / ✗ "CODE_OF_CONDUCT.md:52 still says [INSERT CONTACT METHOD]" | A policy whose contact is a placeholder can't be used. [convention] | Replace it with a real address. |
| `good-first-issues` | open non-PR items labelled `good first issue` or `good-first-issue` (case-insensitive); done criteria means the body contains `- [ ]` or matches `(?i)(done when|acceptance|expected (behaviou?r|result|output)|definition of done)` | ✓ "3 open, all say what done means" / ✗ "none open: label 1–3 small, scoped issues" / ✗ "#4, #9 don't say what done means" | About half of good first issues are never solved by newcomers; clear, scoped ones with a named helper do better. [studies] | "Add: the files involved, what done looks like, how to test, and who will review. Keep them unpaid." |
| `bounty-on-gfi` | open items with a GFI label **and** a bounty label (`bounty`, plus `issue_labels` from `.linus/repos/<slug>/bounty.yml` if it exists; read locally with `policy.load`, no network) | ✓ none / ✗ "#12 is both good first issue and bounty" | Paid beginner issues now attract races of AI-generated PRs; Hacktoberfest stopped counting PRs and curl ended its bug bounty in 2026. [fact] | "Remove one label. Keep good first issues unpaid; pay later verified work with `linus close`." |

### Gate 5: Gets an answer (`answer`)

| id | Inspects | ✓ / ✗ / ? | Why (tag) | Fix |
|---|---|---|---|---|
| `waiting` | outside items opened in the last 90 days with no maintainer reply | ✓ "nobody waiting (N outside issues/PRs, all answered)" / ✗ at least 1 past the promise, listed oldest first / ? "N more not checked (add a token)" when items are unchecked and none checked are overdue | Newcomers who hear back from a maintainer are more likely to come back; only about 4 in 10 contributors whose PR stalled return. [studies] | A link to each item. |

Unanswered items still within the promise are listed as "waiting, within your promise". They are never ✗ and never a next step. The "4 in 10" wording replaces a percentage figure, because the copy test bans percentages.

**Bridge (not a check):** `outside_merged` counts closed PRs with `merged_at` set and an outside, non-bot author.

### Optional JEV readings (cut first)

Make one `jev.ask("ready", state, questions)` call, only if `settings.jev_api_key` is set. Each question is a `Noul`:

| Question | Annotates | State sent |
|---|---|---|
| `intro_clear`: "Does `intro` say what the project is and who it is for?" | `readme-intro` | intro, at most 1,200 chars |
| `contributing_boilerplate`: "Is `contributing` generic text that could belong to any project, with no project-specific commands, paths or names?" | `contributing` | contributing, at most 4,000 chars |

The answer is shown as `model_note = "Linus's reading: yes (p=0.81)"` and **never** changes an outcome or the next steps. Without a key, the footer says "Model readings skipped (no JEV_API_KEY)". If the call raises, the footer says "Model readings failed: <msg>".

### Next-step ordering (`next_steps`, deterministic)

1. Each overdue person, oldest first, as `kind="person"`.
2. `license` if it is ✗.
3. Every other ✗, in this order: `RANK = ("readme", "readme-intro", "readme-install", "readme-usage", "description", "topics", "test-command", "contributing", "bounty-on-gfi", "templates", "ai-policy", "security", "placeholders", "readme-links", "ci", "release", "good-first-issues", "readme-size")`.

The first item is expanded and the next two are shown as one-liners. A ? is never a next step.

### Persistence

`.linus/repos/<slug>/ready.json` (using `repos.home`) holds `{"repo", "checked_at", "promise_hours", "promise_is_default", "report": <json report>}`. **Never** call `repos.register`.

`status_lines` reads `.linus/repos/*/ready.json` with no network and prints, for example:

`acme/widgets · as of 2026-11-29: 1 person waiting past your 3-day promise; next: add a license`

or `…: nothing to fix; nobody waiting`.

## 5. `--draft DIR`: generated files and the rules for writing them

**Rules**
- DIR is created if it doesn't exist.
- If DIR is inside a git work tree (`git -C DIR rev-parse --show-toplevel` succeeds), `git -C DIR remote get-url origin` must normalise to OWNER/REPO, compared case-insensitively. Accepted forms: `https://github.com/o/r(.git)`, `git@github.com:o/r(.git)`, `ssh://git@github.com/o/r(.git)`. If it doesn't match, or there is no origin, exit 2 and write nothing.
- A file is drafted only if the snapshot shows it missing on GitHub **and** it doesn't exist locally.
- Files are opened with mode `"x"`. There is no flag that allows overwriting.
- No HTTP calls. No `git add`, commit or push. No model text.
- The command ends by listing what was written and skipped, then: "Review them, then commit them yourself (git add … && git commit). They're committed under your name."

**Filled fields**

| Field | Value |
|---|---|
| `{name}` | the repo name |
| `{repo}` | OWNER/REPO |
| `{test_command}` | the detected command, else `TODO(you): the command that runs your tests` |
| `{install_command}` | `pip install -e ".[test]"` if pyproject has a test, tests, testing or dev extra or group; else `pip install -e .` if pyproject exists; else `pip install -r requirements.txt` if that file exists; else `TODO(you): how to install` |
| `{promise_text}` | e.g. "3 days" |
| `{ci_line}` | "CI runs the same command on every pull request." when `ci` passes, else empty |

Any `TODO(you)` that remains makes `placeholders` fail. This is intentional.

**`CONTRIBUTING.md`**
```
# Contributing to {name}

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
- Keep one change per pull request, and add or update a test for it.
- Fill in the pull request template, including how you tested.

## Using AI tools

You may use AI tools. If you do:
- Say so in the pull request, and what you used them for.
- Run the code yourself and be ready to explain every line you submit.
- Issues labelled `good first issue` are for people learning the project; please do those yourself.

## Response time

We aim to reply to new issues and pull requests within {promise_text}. If you've heard nothing by then, a polite ping is welcome.
```

**`.github/pull_request_template.md`**
```
## What this changes

## Linked issue
Fixes #

## How I tested it
<!-- The command you ran and what it printed, e.g. `{test_command}` -->

## AI use
- [ ] I did not use AI tools for this change
- [ ] I used AI tools for: ______ (I ran and reviewed every line)
```

**`.github/ISSUE_TEMPLATE/bug_report.md`**
```
---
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
- Python version:
- OS:
```

**`SECURITY.md`**
```
# Security policy

Please don't report security problems in public issues.

{PVR_LINE}

You'll get a reply within {promise_text}. Once a fix is released we'll credit you, unless you'd rather not be named.
```

`{PVR_LINE}` depends on `snap.pvr`:
- If it is `True`: "Report them privately through GitHub: https://github.com/{repo}/security/advisories/new"
- Otherwise: "TODO(you): add a private contact (an email address), or turn on private vulnerability reporting (Settings → Code security) and link https://github.com/{repo}/security/advisories/new here."

**`.github/workflows/tests.yml`** (cut first among the drafts). Written only when `ci` is ✗, the tool is pytest, and the install command has no TODO:
```
name: tests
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
```

Not drafted at all: LICENSE and CODE_OF_CONDUCT. For those, the fix text points to GitHub's license template flow and to the Contributor Covenant 3.0 page.

## 6. Ties to the bounty side

1. **Bridge:** when `outside_merged ≥ 1` and the repo has no `repo.json`, print the one `linus init` line. Before that, Launchpad never mentions money.
2. **`bounty-on-gfi`:** uses the bounty labels from the local `bounty.yml` when `init` has written one.
3. **`init`** ends with a pointer to `ready`.
4. **`status`** shows readiness lines next to the close rows. These are separate records, so `manage.overview` never treats a `ready`-only repo as ready to close.
5. **At 30 days:** cold-start defaults in `policy.starter` and `close`. These are not built tonight.

## 7. `--verify` (stretch; build only if everything above is green by about 3:15)

1. If the tool is not pytest, the row is ? "Linus runs pytest only".
2. Call `sandbox.image_id()`. On `InfrastructureError`: ? "Docker or the base image is missing (`make setup`)".
3. Pick the image with `sandbox.use_repo_image(repo)`. If it returns `BASE_IMAGE`, and either `repos.dependencies({"pyproject.toml": …})` is non-empty or a `requirements*.txt` exists in `paths`: ? "your tests need dependencies Linus hasn't installed: run `uv run linus init {repo}` first".
4. Clone with `git clone --depth 1 --branch {branch}` into `state_dir/ready/<slug>/checkout`, removing it first. For token auth, factor `GitHubSource._sync`'s environment setup into `source.git_auth_env(token)` and use it in both places.
5. Targets are the arguments after `pytest` that don't start with `-` and exist in the tree; otherwise `["tests"]` if it exists; otherwise `[]`.
6. Run `sandbox.pytest(checkout, targets, label="ready")`. Map the outcome:
   - pass: ✓ "ran `pytest tests` on a clean checkout of main@abc1234, no network: 14 passed (2026-11-29)"
   - fail: ✗ "3 failed: test_a, test_b …"
   - error or `InfrastructureError`: ? with the problem
7. Store `{sha, image, command, outcome, passed, failed, date}` in `report.verify`. The exit code stays 0.

## 8. Offline tests

All GitHub traffic goes through `FakeGitHub`. Tests set `load_settings` to a temporary `state_dir`, and `cli._ready_client` is monkeypatched to `fake.client()`. Pure tests build `Snapshot` objects from a `healthy()` factory with overrides, plus a `bare()` factory.

**`test_mdscan.py`**
1. An ATX H1 plus an intro is found. A badge-only first line is not prose.
2. A setext H1 and `<h1 align="center">` both count.
3. An install heading with a fenced block is found; one without a block is not.
4. Relative links:
   - `./docs/x.md#a`, `img/logo.png`, `<img src="assets/a.png">` and the directory link `docs/` all resolve.
   - `https:`, `#x` and `mailto:` are ignored.
   - A README in a subdirectory resolves links from its own directory.
   - Broken links are listed.

**`test_testcmd.py`**

5. A multiline `run: |` containing `uv run pytest -q` gives that command, sourced from the workflow.
6. With no CI, pyproject `[tool.pytest.ini_options]` gives `pytest` from pyproject.
7. Only `tests/test_x.py` gives `pytest` from the tests path.
8. A JS-only tree gives `None`, and `is_python` is False.
9. `tox` in CI gives tool `tox`.

**`test_launchpad.py`** (pure `assess` and `next_steps`)

10. `bare()`: `license`, `readme` and `description` are ✗, `readme-intro…` are ?, and the first three next ids are `license`, `readme`, `description`.
11. `healthy()`: no ✗, `next == []`, and no bridge.
12. License: `NOASSERTION` gives ✗ with "can't recognise"; `CC0-1.0` gives ?; `GPL-3.0` gives ✓.
13. Replies:
    - a stranger's "+1" (NONE) leaves the item waiting;
    - a COLLABORATOR comment clears it;
    - an OWNER review on a PR clears it;
    - a bot comment doesn't clear it;
    - the author's own comment doesn't clear it.
14. Issues opened by dependabot or a MEMBER are never listed.
15. An overdue person outranks a missing license: `next[0]["kind"] == "person"`.
16. An unanswered item within the promise is listed as waiting but is not in `next`.
17. With unchecked items and nobody overdue among those checked, `waiting` is ?, not ✓.
18. Good first issues:
    - GFI plus bounty: `bounty-on-gfi` ✗ naming the issue;
    - a GFI without done criteria: ✗;
    - a GFI with `- [ ]`: ✓.
19. CONTRIBUTING without `pytest` while CI uses `pytest -q`: ✗ mentioning the command. With a `pytest` block: ✓.
20. `[INSERT CONTACT METHOD]` in CODE_OF_CONDUCT: `placeholders` ✗ with file:line.
21. Security: no file and pvr None gives ?; pvr True gives ✓; pvr False gives ✗.
22. With `unknown` set for `releases` and `issues` (rate limited), `release` and `waiting` are ?, and nothing is ✗ from missing data.
23. Every check id is in `RANK` or is `license`, `verify` or `waiting`. The same snapshot always gives the same `next`.
24. **Copy-honesty:** no `why` or `fix` text, and no draft template, matches `(?i)\b(stars?|viral|trending|guarantee[sd]?|popular(ity)?)\b|\d+(\.\d+)?\s?%`.

**`test_ready_cli.py`**

25. A healthy fake gives exit 0, `{r.method for r in fake.requests} == {"GET"}`, and at most 35 calls. `ready.json` is the only new file under `state_dir`.
26. With `GitHub("")` and 15 outside items with comments: at most 25 calls, and the output says "more not checked".
27. Without `--verify` and with no JEV key: `cli.Jev`, `sandbox.pytest` and `sandbox.image_id` are monkeypatched to raise, and the run still exits 0.
28. A repo 404 exits 1 with "Can't open". `--promise 9x` exits 2.
29. `--json` output parses with `json.loads` and has the keys in §1.
30. `--promise 2d` is saved; the next run without the flag uses 48h and doesn't show "(default".
31. `--draft tmp`:
    - it writes CONTRIBUTING.md containing the detected test command, the PR template, the issue template, and a SECURITY.md containing `TODO(you)`;
    - the request count equals a run without `--draft`;
    - after the user edits a file, a re-run leaves it unchanged and reports it as skipped.
32. `--draft` into `git init` plus `remote add origin https://github.com/other/repo` exits 2 and writes nothing.
33. A snapshot containing the drafted SECURITY.md makes `placeholders` ✗.
34. `status`:
    - with only a `ready.json`, it prints the readiness line and not "No repos yet";
    - with nothing, the message names both `ready` and `init`.
35. `init` output on the fake contains `linus ready`.
36. The fake sets `x-ratelimit-remaining: 43`, and the output contains "43 left this hour".
37. (Stretch) `--verify` with a mocked sandbox: pass gives ✓ with counts, fail gives ✗, `InfrastructureError` gives ?, and the base image with declared dependencies gives ? with the init hint.

## 9. Build order and cut line

| Until | Work |
|---|---|
| 0:30 | FakeGitHub extensions, `healthy()`/`bare()` fixtures, the `rate_remaining` line |
| 1:30 | `mdscan.py`, `testcmd.py`, `gather` (tests 1–9) |
| 2:30 | `assess`, `next_steps`, persistence (tests 10–24) |
| 3:10 | CLI rendering, `--json`, `--all`, the `status` and `init` lines, README section (tests 25–30, 34–36) |
| 3:40 | `--draft` (tests 31–33) |
| 4:00 | JEV readings |
| stretch | `--verify` (test 37) |

**Cut order:** `--verify`, then JEV, then the `tests.yml` draft, then the rest of `--draft`, then the `status` lines.

**Never cut:**
- the GET-only gather;
- the three outcomes;
- the maintainer-reply rule;
- people first in next steps;
- the copy test;
- offline tests.

## 10. Acceptance criteria

- [ ] `uv run linus ready OWNER/REPO` works with no GITHUB_TOKEN, no JEV or OpenAI key, and no Docker, on a public repo.
- [ ] A default run sends only GET requests; at most 25 calls without a token and at most 35 with one; it writes only `.linus/repos/<slug>/ready.json`.
- [ ] Every check is ✓ (with how), ✗ (with a fix) or ?. A ? never counts as a failure.
- [ ] There is no score, percentage, grade or stage label anywhere in the output.
- [ ] An overdue outside person is always the first next step. Only OWNER, MEMBER or COLLABORATOR comments or reviews count as replies.
- [ ] The promise is configurable, saved, and labelled when it is the default.
- [ ] `--draft` never overwrites, refuses a clone of another repo, makes no HTTP calls, writes no LICENSE or code of conduct, and never runs git commit.
- [ ] JEV readings never change an outcome or the next steps, and are skipped cleanly without a key.
- [ ] The copy-honesty test passes, including on the draft templates.
- [ ] `status` shows readiness lines, `init` points to `ready`, and the README has a short "Starting a new project? `linus ready`" section.
- [ ] `uv run pytest` passes: all new tests plus the existing suite, unchanged.
- [ ] Commits use the local git identity only, with no AI co-author trailer, as the founder asked.

## 11. Out of scope tonight

- Any write to GitHub: no `--pr`, topics, description, settings or labels.
- Running README quickstart blocks, and any sandbox with network access.
- Model-written text of any kind.
- Good-first-issue drafting or scoring beyond the done-criteria regex.
- PR-cap advice and triage.
- Launch, traffic, funding and Scorecard features.
- Test detection for languages other than Python.
- Follow-up "waiting again" tracking: only the first maintainer reply is measured.
- Telemetry.
- `--verify` unless it is reached as the stretch goal.

Code read to ground this spec (nothing in the repo was modified): `src/linus/cli.py`, `github.py`, `repos.py`, `config.py`, `jev.py`, `manage.py`, `sandbox.py`, `source.py`, `tests/conftest.py`, `README.md`.
