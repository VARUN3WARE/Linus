# Contributing to Linus

This guide is for **this repository** (`VARUN3WARE/Linus`).

`linus ready --draft` (and `--pr`) write short starter files for *other* repos
Linus audits. Those drafts are not a substitute for this guide. If you are
hardening a project you maintain, use Launchpad on that repo; if you are
changing Linus itself, follow the sections below.

## Who this is for

- **Maintainers using Linus** on your own bounty pool or Launchpad workflow:
  start with the [README](README.md) (`make setup`, `linus init` / `close`,
  `ready` / `pulse` / `triage` / `facts`). Open an issue if the product
  behavior is unclear or broken for your repo.
- **Contributors to Linus**: develop and test here; send PRs against this
  codebase (setup and expectations below).
- **People filing issues**: bugs, false pays/rejects, sandbox oddities, and
  feature ideas are welcome. Say what you ran, what you expected, and what
  you got. Security holes go through [SECURITY.md](SECURITY.md), not a public
  issue.

## Develop and test

**You need:** [uv](https://docs.astral.sh/uv/), Docker (for the sandbox image),
and Python 3.10+.

```bash
git clone https://github.com/VARUN3WARE/Linus && cd Linus
cp .env.example .env   # add keys only when you need live model / GitHub calls
make setup             # uv sync + build the linus-sandbox image
make test              # or: uv run pytest -q tests
```

`make setup` syncs dependencies and builds `linus-sandbox`. Many unit tests
run without API keys; commands that talk to GitHub or models need the values
in `.env.example`.

Useful checks while iterating:

```bash
uv run pytest -q tests
uv run linus doctor    # environment / sandbox sanity
uv run linus demo      # full close on the bundled demo month (needs setup + keys)
uv run linus eval      # score a close against ground truth
```

## Pull requests

- Keep the change focused: one problem per PR when you can.
- Run `make test` (or `uv run pytest -q tests`) before you open or update the PR.
- Say what changed and how you verified it. Link an issue when there is one.
- Prefer small diffs. Do not rewrite unrelated docs, configs, or formatting.
- Do not commit secrets (`.env`, tokens, API keys).
- Match the tone and structure of nearby code and tests; add or extend tests
  when behavior changes.
- By contributing, you agree your work is licensed under this project's
  [MIT License](LICENSE), and that you will follow the
  [Code of Conduct](CODE_OF_CONDUCT.md).

## Conduct and security

Community standards: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

Private vulnerability reports: [SECURITY.md](SECURITY.md).
