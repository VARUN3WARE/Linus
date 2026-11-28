# Launchpad: how `linus ready` was decided

Linus pays for verified work, which only helps once contributors show up. The
hard part for a first-time maintainer is before that: getting a new project
found, trusted, tried and contributed to. Before writing code for that, we ran
a small council of AI agents on November 29, 2026, and kept everything they
wrote.

| Step | Who | What they did | File |
|---|---|---|---|
| 1 | Researcher: repo foundations | What makes a visitor trust and try a new repo; README, license, community files, badges, templates (peer-reviewed studies first) | [research-1-foundations.md](research-1-foundations.md) |
| 1 | Researcher: discoverability and launch | How new projects honestly get their first users; launch channels and their rules; the fake-star problem | [research-2-launch.md](research-2-launch.md) |
| 1 | Researcher: contributor cold start | Newcomer barriers, good first issues, response time, bounties and AI-generated PR slop in 2025-2026 | [research-3-contributors.md](research-3-contributors.md) |
| 1 | Researcher: recognition, funding, tools | Grants, sponsorship and awards a young project can win, and what existing tools don't do | [research-4-recognition.md](research-4-recognition.md) |
| 2 | Judge | Spot-checked the key claims with its own searches, scored each report, resolved contradictions, ranked the levers, wrote the do-not-build list | [judge.md](judge.md) |
| 3 | Project manager vs AI designer | Two rounds: opening proposals, then concessions, disagreements and revised MVPs | [debate.md](debate.md) |
| 4 | CEO | The decision (who won which argument and why), what we're not doing, the 30/60/90-day roadmap, and the build spec the code follows | [ceo-decision.md](ceo-decision.md) |

## What came out of it

One read-only command, `linus ready OWNER/REPO`. It follows the path a stranger
takes through a repo (find it, be allowed to use it, run it, contribute, get an
answer) and grades nothing. It leads with one next step, and people waiting on
a reply always come first. See the [README](../../README.md#starting-a-project-linus-ready).

Decisions worth knowing before changing it:

- **No score, percentage or stage label.** The judge's do-not-build list rules out
  "health theatre"; per-gate counts show progress without a grade.
- **? is not ✗.** Anything Linus couldn't read is unknown, never a failure. The
  dogfood target is zero false ✗ on well-run repos.
- **Only owners, members and collaborators answer.** A stranger's "+1" must not hide
  the newcomer most at risk of leaving.
- **No money on good first issues.** Paid beginner issues now attract races of
  AI-generated PRs (Hacktoberfest stopped counting PRs and curl ended its bug
  bounty in 2026). `ready` flags a `bounty` label on a good first issue.
- **No model-written files, no license text, no posting.** Drafts are filled
  templates the maintainer reviews and commits under their own name.
- **Copy is tested.** `tests/test_launchpad.py::test_copy_is_honest` fails if any
  check, fix or draft mentions stars, virality, popularity or a percentage.

## Changes from the spec, found by running it

- Account-wide community files: GitHub shows `OWNER/.github`'s CONTRIBUTING,
  SECURITY and templates on every repo without its own. The spec didn't read them,
  which gave a false ✗ on a well-run repo; `ready` now reads that repo too.
- Open issues are read without `since` (it filters on last update and would hide an
  old good first issue nobody touched).
- The per-run call ceiling (35 with a token, 25 without) is one total budget; reply
  lookups get what the other reads leave.
- A CI line with a `${{ matrix }}` expression is shown as the tool's plain command
  (`tox`), since it only works inside CI.
- A workflow Linus didn't read makes CI ?, not ✗.
