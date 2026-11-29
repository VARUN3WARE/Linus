# `linus ready` dogfood, November 29, 2026 (33 repos, three review rounds)

The CEO's ship gate for `linus ready` (see
[`docs/launchpad/ceo-decision.md`](../docs/launchpad/ceo-decision.md)) was **no
false ✗ on well-run repos**, within the call budget, in under 30 seconds. We ran
it in two stages with a read-only token. The first stage used 21 public
Python repos; round 3 below adds 12 JavaScript/TypeScript, Rust and Go repos,
for 33 in all:

- **12 young Python repos.** Created May to November 2026, 15 to 400 stars, from
  GitHub search. They're named here only as A to L: this page is about Linus's
  accuracy, not their maintainers.
- **9 established, well-run Python libraries.** itsdangerous, click, attrs,
  structlog, httpx, sqlite-utils, pluggy, more-itertools and pip-tools.

Every ✗ on the established libraries was checked by hand against the repo, through the
GitHub API.

## Round 1: what the spec got wrong

The first pass, run exactly as specified, gave a false ✗ on 7 of the 9 established
libraries. One repo crashed. Each cause, and the fix:

| Cause | Where we saw it | Fix |
|---|---|---|
| Account-wide community files in `OWNER/.github` weren't read | CONTRIBUTING, SECURITY and AI policy on a Pallets repo | Read `OWNER/.github` when the repo has none of its own (GitHub shows those files on every repo) |
| Indented code blocks weren't counted | `## Installation` followed by `    pip install …` | Count indented blocks as code |
| A logo in place of a `# title` failed the opening check | Two libraries whose README opens with an HTML logo | The opening paragraph is what counts; the H1 is optional |
| An example above any "Usage" heading wasn't counted | A README whose first code block is the example | Any non-install code block counts as an example |
| Template code inside HTML comments looked like broken links | `{sponsor[…]}` in a generator comment | Strip HTML comments before reading links |
| Dual licensing reads as "GitHub can't recognise your license" | `LICENSE-APACHE` + `LICENSE-MIT` give NOASSERTION | Several license files make it ?, not ✗ |
| CI running `scripts/test` or a Makefile target read as "no CI" | Two libraries | Workflows with no recognised command make it ?, not ✗ |
| CONTRIBUTING that runs tests through its own script read as missing the command | `scripts/test` in CONTRIBUTING | Any code that runs tests counts |
| A renamed repo crashed (301) | `jazzband/pip-tools` → `pypa/pip-tools` | `ready`'s read-only client follows redirects and says the repo moved |

An independent code review found 13 more problems, all fixed with a regression
test each, including:

- a crash on rich markup in repo text under `--all`;
- a 5xx being treated as a rate limit;
- READMEs over 1 MB, which GitHub returns without text;
- repeated headings, which were slow and gave false ✗;
- `../../issues` links, which point to GitHub's own pages;
- empty repos (GitHub answers 409);
- truncated trees;
- more than 100 recent open items;
- a call limit on the reply lookups that counts retries (the 20 or so fixed reads
  before them aren't capped).

## Round 2: after the fixes

| | Young repos (12) | Established libraries (9) |
|---|---:|---:|
| Calls per run (max 35) | 10 to 35 | 15 to 35 |
| False ✗ (checked by hand) | not audited | **0** |
| Repos with someone waiting past 72h | 3 | 8 |

Wall time is 5 to 10 seconds per repo.

Every ✗ still standing on the established libraries is true by the check's
definition. We confirmed each against the API:

- **No install command anywhere in the README.** Four libraries keep install
  instructions in their docs site.
- **No stated AI policy.** Six libraries.
- **No open issue labelled good first issue.** Six libraries.
- **No issue or PR templates, no SECURITY file with private reporting off, no
  CONTRIBUTING, no topics.** Each confirmed individually.
- **Outside issues and PRs with no reply from an owner, member or collaborator.**
  We opened several by hand: no comments, or only a bot's review.

Whether an established library *should* have a good first issue or an AI policy is
a fair question. `ready` is built for repos that are starting out, where both are
the point.

## Round 3: JavaScript/TypeScript, Rust and Go

After `ready` learned other ecosystems, we added 12 well-run repos: ky, express,
chalk, zod and vite; ripgrep, bat, serde and clap; cobra, fzf and bubbletea.
Monorepos and workspaces were included on purpose.

The first pass gave false ✗ on six of them:

| Cause | Fix |
|---|---|
| One-line pitches under 8 words ("Terminal string styling done right") | 4 words make an opening |
| A pitch inside the README's HTML header (a centred `<p>` under a logo) | Read text from that header too |
| A `[dependencies]` TOML snippet is how a crate installs | Counts as install instructions |
| `cargo add`, `go get`, `sudo port install`: installs that read as usage examples | A wider install-line list |
| In Go, the import line is the install | A quoted import of the module counts |

A third independent review then found these, all fixed with tests:

- **A regression for Python repos.** A Django app with a React frontend
  (GitHub labels it TypeScript) was treated as a Node project. Python packaging
  now always means Python.
- **CI lines read as test runs when they install or only print.** For example
  `yarn add -D jest`, `cargo test --no-run` and `echo go test`.
- **Missing test layouts.** `test:*` scripts, Cypress specs and `.mjs` tests
  weren't recognised.
- **Installs that named the wrong package.** A private npm package was pointed
  at someone else's package of the same name, and crates and Go modules used the
  repo name instead of their real names.
- **Mistakes in triage and facts.** Python-only signals in triage, and wrong
  release, license and merged-PR facts in `facts`.

After the fixes, all 33 repos were re-run: same outcomes, at most 35 calls each.
Across the 21 established repos, every content ✗ left was checked by hand and
is true by the check's definition:

- README with no install command: four Python libraries and three others.
- README with no code example: clap (only `cargo add clap`), structlog and vite
  (READMEs that point to docs sites).
- No topics: more-itertools.

## Round 4: the young repos, audited one by one

Every ✗ on the 12 young repos except `waiting`, 49 in all, was checked against
GitHub by hand (read-only API calls). **47 were true; 2 were false**, both
`ai-policy`:

- One CONTRIBUTING stated its AI rule as a sentence under "Pull requests".
- The other used a heading called "Agent attribution".

`ready` now also reads disclosure wording in the body ("if you used an AI
assistant…", agent attribution), without treating every mention of "agent"
as a policy.

The audit also found three fixes that could be more helpful, all changed:

- An install command taken from pyproject.toml's name now says it works only
  once the package is published on PyPI, and gives the GitHub install until
  then.
- A Home Assistant (HACS) integration gets HACS steps, not a pip command.
- A CONTRIBUTING that sends people to private reporting while it's turned off
  now says so.

## What this doesn't show

- 33 repos is a small sample (21 Python, 12 others). The young repos' ✗ were
  audited once (round 4), by an agent with read-only API access, not by the
  repos' maintainers.
- Organisation members whose membership is private look like outside contributors
  to anyone outside the organisation. This run used a token from outside every
  organisation, so some "waiting" items on org repos could have hidden member
  replies. The ones we opened by hand had none. A maintainer running `ready` on
  their own org's repo with their own token sees members correctly. Without a
  token, `ready` now says so.
- `--verify` was tested with a mocked sandbox only. The sandbox image wasn't built
  on this machine.

To reproduce, run with any read-only token:

```bash
GITHUB_TOKEN=... uv run linus ready OWNER/REPO --json
```
