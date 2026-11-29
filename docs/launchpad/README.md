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
| 5 | CEO, round 2 | After the build, dogfood, reviews and a usability test: the next three things to build | [ceo-round-2.md](ceo-round-2.md) |

## What came out of it

One read-only command, `linus ready OWNER/REPO`. It follows the path a stranger
takes through a repo (find it, be allowed to use it, run it, contribute, get an
answer) and grades nothing. It leads with one next step, and people waiting on
a reply always come first. See the [README](../../README.md#starting-a-project).

Decisions worth knowing before changing it:

- **No score, percentage or stage label.** The judge's do-not-build list rules out
  "health theatre"; per-gate counts show progress without a grade.
- **? is not ✗.** Anything Linus couldn't read is unknown, never a failure. The
  dogfood target is zero false ✗ on well-run repos.
- **Only owners, members and collaborators answer.** A stranger's "+1" must not hide
  the newcomer most at risk of leaving.
- **No money on good first issues.** Paid beginner issues now attract races of
  AI-generated PRs (Hacktoberfest stopped counting PRs and curl ended its bug
  bounty in 2026). `ready` flags a `bounty` label on a good first issue,
  unless the repo's rules already keep good first issues unpaid (`cold_start`).
- **No model-written files, no license text, no posting for you.** Drafts are
  filled templates the maintainer reviews and commits under their own name;
  `--pr` opens a pull request only when asked, with the maintainer's token.
- **Copy is tested.** `tests/test_launchpad.py::test_copy_is_honest` fails if any
  check, fix or draft mentions stars, virality, popularity or a percentage.

## Roadmap status

The CEO's plan had one command tonight and a 30/60/90-day roadmap. What exists
now, measured against it:

| Plan | Item | Status |
|---|---|---|
| Tonight | `linus ready` with `--promise`, `--all`, `--json`, `--draft`, status/init links | Built |
| Tonight (stretch) | `--verify`: tests on a clean checkout in the sandbox | Built; tested with a mocked sandbox only |
| Tonight (cut first) | JEV readings as notes | Built; untested live (no key on the build machine) |
| 30 days | Dogfood on 10 to 15 young Python repos | 33 repos (12 young, 21 established; 12 not Python); see [`evals/READY_DOGFOOD.md`](../../evals/READY_DOGFOOD.md) |
| 30 days | `ready --pr`: drafts as a branch and a draft PR, behind a flag | Built |
| 30 days | Cold-start defaults in the starter rules, enforced in `close` | Built (`cold_start:` in bounty.yml) |
| 30 days | README quickstart blocks run in a networked install sandbox | Not built: a security decision, not a night's work |
| 30 days | Readiness receipt that `linus receipt` re-runs | Not built |
| 60 days | Read-only triage applying the slop checks as recommendations | Built (`linus triage`) |
| 60 days | Weekly pulse: first-timers, returning, p50/p90 first reply | Built (`linus pulse`) |
| 60 days | Good-first-issue scoring and drafted candidates | Partly: a prefilled new-issue link and a good-first-issue template; no model text (round 2) |
| 60 days | Release nudge | Built: commits since the last release, a note when work sits unreleased |
| 60 days | Contributor credits from the ledger | Not built |
| 90 days | Funding evidence packet | Built as `linus facts`, without a program list (programs change; it names none) |
| 90 days | JS/TS, Rust and Go test detection | Built in `ready` (`--verify` stays pytest-only) |
| 90 days | Launch channel checks, Scorecard, org vs personal guidance | Org vs personal is a note in `facts`; the rest is not built |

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

## Usability test

After the build, an agent played a student with a first open-source Python
project. It used `ready`, `--draft`, `pulse`, `triage` and `facts` on a
simulated repo at day 0, at one week and at one month, and on real repos. It
read only the README section. What it found, and what changed:

| Finding | Change |
|---|---|
| Day 0 showed 13 ✗ at once; four of them were fixed by one `--draft` run | Two or more ✗ from missing starter files become one next step |
| `verify` stayed ? on every run; ✓ for "no bounty on good first issues" with no issues at all | Checks that don't apply yet are left out of the counts |
| `ready`, `pulse` and `facts` seemed to disagree about the last 90 days | `ready` says "open issues or PRs from others", lists old open items that never got a comment, and says which PRs the merged count covers |
| Fixes promised a tests.yml and "your real test command" the draft didn't have | Those words appear only when true |
| Jargon: "outside", "OSI", "reply promise", "gate", `[studies]`, `!`, check ids, the model-key line | Plain words, a ✓/✗/? legend, "(research)", "Note:" |
| A pasted `https://github.com/OWNER/REPO` link was refused | Links work in ready, pulse, triage and facts |
| No help choosing among several PRs for the same issue | `triage` groups them, nothing-found first |
| `pulse` on day 0 read as a failure ("none answered") | "nobody has asked anything yet" |

Not changed: per-gate counts stay ✓/✗ rather than "3 of 8 done". The CEO's
memo ruled out anything that reads as a score.

## Round 2 builds

What the CEO picked after the usability test ([ceo-round-2.md](ceo-round-2.md)), all built:

1. **Day 0 with no issues.** A link that opens your first good first issue on
   GitHub, labelled and prefilled with a "Done when" checklist, your test
   command and the reviewer. `--draft` and `--pr` add a good-first-issue
   template.
2. **Re-runs show progress.** "Since your last check: fixed … · new to do …".
   Starter files that were drafted but never pushed become "push the N
   starter files you drafted", with the git commands. After `--pr`, the step
   is "merge your starter-files pull request".
3. **Choosing among PRs for the same issue.** `triage` lays them side by side
   (what it found, CI status, tests, size, age), names which to review first
   by a stated rule and drafts a thank-you note for the others.

## Second usability test

After round 2, a second test walked a project from day 0 through drafting,
forgetting to push, pushing, three PRs for one issue and a reply. The re-run
loop worked but was partly hidden. These changed:

- **Drafted but unpushed files.** The step now moves up to right after the
  license, with the exact `git add … && git push` command, and the `--draft`
  hint disappears once the files exist.
- **The since line.** It now reports replies, changes in how many people are
  waiting, and new ✗ from checks that didn't apply before.
- **Competing PRs.** When several PRs fix the same issue, `ready` points to
  `triage`.
- **`--all`.** It's a readable list with each fix and link.
- **Wording.** `triage` says "suggested review order … you decide",
  explains why CI may not have run (first-time contributors need "Approve
  and run"), and `pulse` no longer quotes a median of one.

## How it was checked

Every finding below was fixed in its own commit, with a regression test.

| Check | What it found |
|---|---|
| Dogfood on 33 public repos (12 young, 21 established; Python, JS/TS, Rust, Go), re-run after every change | Rounds 1 and 3 found false ✗ on well-run repos. Since then, every ✗ on the established repos has been checked by hand and is true. See [`evals/READY_DOGFOOD.md`](../../evals/READY_DOGFOOD.md) |
| Five independent code reviews | A money hole in cold start: a good first issue was payable through a docs PR. Also a regression for Python repos with a JS frontend, false ✗ on odd layouts, state bugs in the re-run loop, and a since-line that reported unread items as answered |
| A claims audit (docs against code) | Overstated call limits, "draft PR" when GitHub may refuse drafts, Python-only parts described generally |
| Two usability tests, run as a first-time maintainer | Day 0 had too many ✗; jargon; the re-run loop's commands were hidden |
| A security review (all GitHub data treated as attacker-controlled) | Terminal escape injection through issue titles; YAML alias expansion in bounty.yml; slow regexes on crafted text; `--draft` writing through a symlink. Shell injection, token handling and `--pr`'s write scope checked out sound |
