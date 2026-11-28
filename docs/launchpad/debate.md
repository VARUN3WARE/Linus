# Debate: project manager vs AI designer

## Round 1: project manager's opening

# Opening proposal (Project Manager): Launchpad, `linus ready`

## The user and the problem

The user is a developer, often maintaining a project for the first time, who has pushed a working Python project to GitHub. They want strangers to find it, try it, trust it and send a first pull request. What blocks them this week is usually one or two concrete things, such as a README with no install line or two newcomers waiting six days for a reply, and nobody tells them which.

## The product

**Feature:** Launchpad. **New command tonight:** `linus ready OWNER/REPO`.

**Job to be done:** "Tell me what stops a stranger from using or contributing to my repo right now, and what to do next, in order."

### Why one new command

I argue against `init --fresh` plus `doctor --launch`:

- `init` writes labels, rules and a Docker image. A beginner's first contact should be read-only and need nothing installed.
- `doctor` answers a different question: is Linus's machinery working?
- `ready` needs only a GitHub token, or no token at all on a public repo. It needs no Docker and no model keys. Today's setup (Docker, two model keys, `make setup`) suits a funded maintainer and loses a beginner at step one.

### What it does

`ready` is read-only and makes about 30 API calls, which fits within the 60 per hour GitHub allows without a token. It walks a stranger's path through four gates:

1. **Find:** the repo has a description and has topics (at most 20, lowercase).
2. **Try:** the README has an H1 with a one-line summary, an install section and a usage code block. The repo has an OSI-approved SPDX license.
3. **Trust:** the repo has
   - a CI workflow;
   - at least one release or tag;
   - SECURITY.md or private vulnerability reporting (shown as "unknown" without admin access);
   - if it has a code of conduct, a named contact in it.
4. **Contribute:** the repo has
   - a CONTRIBUTING file whose test command matches what pyproject or CI actually runs;
   - issue and PR templates;
   - 1 to 5 good first issues with done criteria.

   This gate also lists **people waiting**: newcomer issues and PRs with no human reply past the maintainer's promise.

The output is **the next three things to do**, not a score. Each item says what is wrong, one line on why it matters to a stranger (never "more stars"), and the exact fix. The output also shows a **stage**:

| Stage | Meaning |
|---|---|
| Draft | Not yet ready for strangers |
| Ready to try | A stranger can install and use it |
| Ready for contributors | A stranger can make a first contribution |
| Ready to reward | An outside contributor has merged a PR |

At "Ready to reward", `ready` suggests `linus init` with a bounty pool. That is the bridge to the existing product: Linus gets you your first contributors, then pays the ones who stay, with proof.

### Flags

- `--json`: machine-readable output.
- `--promise 72h`: the maintainer's own response promise, stored in `repo.json`. The default is labelled as a default, because the evidence for any fixed number is weak.
- `--write DIR`: renders short starter files into a local folder for review. It writes nothing to GitHub. The files are:
  - CONTRIBUTING with the real test command;
  - a PR template with a test plan and an AI-use disclosure line;
  - an issue template;
  - SECURITY.md.

### The core loop, weekly, about 5 minutes

1. Run `linus ready`.
2. Answer the people waiting and do the top item.
3. Re-run it and watch that item turn green.

`linus status` gains one line per repo from the last snapshot, for example "acme/widgets: 2 people waiting; next: add install section". Status stays offline.

## MVP for tonight (4 hours, one agent)

`src/linus/launchpad.py` has two halves:

- `gather(gh, repo) -> facts` does all the GitHub I/O. It reuses `repos.tree`, `repos.read_file` and `repos.dependencies`, so "the real test command" comes from code Linus already trusts.
- `assess(facts, promise, now) -> Report` is pure.

Most tests use plain dict fixtures. `FakeGitHub` already serves contents, trees, issues and comments; it needs only a `/releases` route.

### Hour by hour

1. **`gather` and fixtures.** It fetches:
   - the repo;
   - the tree;
   - five file reads at most;
   - one release;
   - open issues from the last 90 days;
   - comments, only for newcomer items that have any (20 at most).
2. **The four gates.** Deterministic README and CONTRIBUTING parsing, the test-command match, ordering of the next three, and rendering with rich.
3. **People waiting.**
   - A newcomer is an author whose `author_association` is FIRST_TIMER, FIRST_TIME_CONTRIBUTOR, NONE or CONTRIBUTOR.
   - The first human response is the first comment by someone who is neither the author nor a bot.
   - Write the snapshot to `ready.json` and add the `status` line.
4. **Optional JEV flags, then `--write`.**
   - JEV asks two yes/no questions:
     - Does README paragraph 1 say what the project is and who it is for?
     - Is this good first issue scoped, with done criteria?
   - Each answer is shown with its probability. With no key, the step is skipped and the output says so.
   - **Stretch:** `--verify` runs the default branch's tests in the repo's existing sandbox image and reports "tests pass on a clean checkout, receipt `<hash>`".

**Cut order if late:** `--verify`, then `--write`, then JEV. **Never cut:** the read-only gates, people waiting, the next-three ordering, and offline tests.

### Definition of done

- A default run sends only GET requests (assert on `FakeGitHub.requests`).
- It runs with no token, no model keys and no Docker.
- A bare repo gives Draft, and its next three are license, README install and usage, and description.
- A complete fixture gives no findings.
- Comments from bots or from the author never count as a response.
- `--write` touches no network.
- The existing suite stays green.

### Out tonight

- Any write to GitHub: no `--pr`, no topic or settings edits.
- READMEs rewritten by a model.
- Launch, traffic and funding features.
- Generated license or code-of-conduct text. Link to GitHub's license picker and the Contributor Covenant instead.

## What waits

**30 days**

- `ready --pr`: delivers the starter files as a branch plus a PR, behind an explicit flag.
- "Docs are true": run the README quickstart in a new install sandbox that has network access, with timeouts and a first-class "not verifiable" outcome. Network access for untrusted code is a security decision, not a 4-hour task.
- New-repo bounty defaults enforced in `close`:
  - no money on good first issues;
  - a first paid PR requires an earlier merged, unpaid PR.
- Good-first-issue drafting for the human to edit and post.

**60 days**

- A weekly pulse with traffic snapshots. This needs admin read access and cron.
- A nudge when no release has gone out for a while.
- Contributor credits from the ledger, given with consent.
- `ready --launch`: channel eligibility dates and draft linting. It never posts.

**90 days**

- A funding evidence packet and a dated `programs.yml`, but only if someone owns the 90-day refresh.
- Reading the Scorecard result.
- Guidance on org versus personal accounts.
- Ecosystems beyond Python.

## How it uses Linus's strengths

- **GitHub client:** retries, rate limits, pagination and the offline `FakeGitHub` harness come for free.
- **Dependency parsing:** the same code that builds sandbox images checks CONTRIBUTING against reality, not against a template.
- **Sandbox and receipts:** `--verify`, the centre of the 30-day plan, emits a re-runnable proof that the documented commands work. Presence checkers like Scorecard and the community profile cannot produce that.
- **JEV:** the same `ask()` pattern as `doctor`. Code decides the gates, the models flag, and the human writes and posts.
- **Bounties:**
  - Tonight, `ready` warns when `bounty` sits on a good first issue.
  - "Ready to reward" hands off to `init` and `close`.
  - Later, the ledger feeds contributor credits and the count of returning contributors.

## Success metrics

Linus has no telemetry and shouldn't add any.

- **Ship gate tonight:**
  - the definition-of-done tests pass;
  - a run takes under 30 seconds with no keys;
  - a run uses about 30 API calls at most.
- **Two-week dogfood:** run `ready` read-only on 10 to 15 young public Python repos and on our own. Targets:
  - fewer than 10% of findings judged wrong by a human reviewer;
  - the top three judged the right next steps on at least 7 of 10 repos.
- **Maintainer-facing headline:**
  - median and 90th-percentile time to first human response for newcomers;
  - outside contributors with a merged PR;
  - returning contributors.

  Stars are shown, but never first.
- **Activation:** from snapshots users choose to share, the share of users who re-run within 7 days with at least one item resolved.

## Biggest risks

1. **Scope creep tonight.** We have twelve levers, one agent and four hours. The cut order and the no-GitHub-writes line hold it.
2. **Checklist theatre.** Presence checks exist elsewhere. Where it is cheap, each check verifies the thing is true:
   - the test command matches the config;
   - the code of conduct has a contact;
   - good first issues have done criteria.

   `--verify` is the core of the roadmap.
3. **Guilt-driven burnout.** People waiting are shown as names and links against the maintainer's own promise, never as a grade.
4. **Implying popularity.** The copy says what each fix does for a stranger, never that it brings stars.
5. **Onboarding that doesn't fit a beginner.** If `ready` needed Docker, beginners would be lost on day 0. It doesn't.
6. **Python first.** The gates are language-agnostic; the test-command check and `--verify` are Python-only, and `ready` says so.

## Round 1: AI designer's opening

# Opening proposal from the AI designer: Launchpad, one command a newcomer keeps re-running

## The user and the problem

The user is someone who has working code, a fresh public repo, and no idea what strangers need before they will trust it, run it, or contribute to it. Today they get either nothing or a 40-item checklist from a blog post. They can't tell which items matter, which are true for their repo, or what to do first, so they guess, paste boilerplate, and wait for stars that never arrive.

## The product: Launchpad (`linus ready`)

I am proposing **one new verb** rather than spreading the feature across `init --fresh`, `doctor --launch` and `status`.

- `doctor` already answers "is my Linus install working?" (keys, Docker, JEV). Adding "is my project ready?" to it mixes two audiences.
- A beginner remembers one command. The command should name the question they are actually asking: *is my repo ready for strangers?*

### Commands

| Command | What it does |
|---|---|
| `linus ready OWNER/REPO` | Read-only check of the repo, ordered as the path a stranger walks. Prints **one next step**, plus a compact view of everything else (`--all` expands it). |
| `linus ready OWNER/REPO --run` | Adds the proof: clones the default branch and runs the test command the docs give, in the repo's existing no-network sandbox. Writes a dated record (commit SHA, image id, command, outcome). |
| `linus ready OWNER/REPO --draft [--license SPDX]` | Writes missing files as drafts. If the current directory is a clone of OWNER/REPO, they go into the working tree and existing files are never overwritten. Otherwise they go into `.linus/repos/<slug>/drafts/`. The user reviews `git diff` and commits under their own name. Linus never commits, pushes or posts. |

### The stranger's path

The five stages follow what a visitor goes through, and each check has exactly three outcomes:

- **✓ verified**, always saying *how*: "ran `pytest -q` in a clean sandbox: 14 passed, main@3f2a9c1".
- **✗**, with one concrete fix.
- **? not checked**, with the reason and what would unlock it.

"Not checked" is never shown as a failure.

1. **Find it and get it.**
   - Description present.
   - 1–20 lowercase topics.
   - README has an H1, a short first paragraph, an install section and a usage code block.
   - Relative links and images resolve in the tree.
   - 5 badges or fewer; README under 500 KiB.
   - Optional JEV flag: "does paragraph 1 say what it does and for whom?"
2. **Allowed to use it.**
   - SPDX id from `GET /license`, checked against an embedded OSI list.
   - `NOASSERTION` gets the message "GitHub can't recognise your license; use the verbatim text."
3. **Can run it.**
   - A test command can be found (pyproject, CI workflow, or CONTRIBUTING).
   - With `--run`, it passes in the sandbox.
4. **Can contribute.**
   - CONTRIBUTING exists and contains the *real* test command (string match against stage 3).
   - Issue templates and a PR template.
   - An AI-use policy section.
   - A code of conduct whose contact isn't a placeholder.
   - SECURITY.md, and private vulnerability reporting enabled (shows ? if the token can't see it).
   - Optional JEV flag: "is this CONTRIBUTING generic boilerplate?"
5. **Gets an answer.**
   - Open issues and PRs from non-members with no reply yet from an owner, member or collaborator. Bots and the author are excluded.
   - Shown as people, oldest first.

### Terminal sketch

```
$ uv run linus ready acme/widgets
Is acme/widgets ready for strangers?   main @ 3f2a9c1 · 2026-11-29

 1 Find it and get it     ✓ 5  ✗ 1  ? 1 (no JEV key)
 2 Allowed to use it      ✗ no license
 3 Can run it             ? not run yet (add --run; needs Docker)
 4 Can contribute         ✗ 3
 5 Gets an answer         ✓ nobody waiting

Next: add a license.
  Without one, nobody may legally use, copy or change your code.   [fact]
  You choose it; Linus won't pick for you: https://choosealicense.com
  Then: uv run linus ready acme/widgets --draft --license MIT
```

### The core loop

You sit down, run `linus ready`, do the one next thing, and re-run until it turns green. The same command changes with the repo:

- **Week 1:** it is a setup path.
- **Weeks 3 and later:** stages 1–4 are green and quiet, and stage 5 becomes the headline: "2 people are waiting: @newdev, issue #12, first issue, 4 days, no reply."

### Design rules I will defend

- **The first run needs nothing.** No token is required for a public repo (the run makes about 15 calls), and Docker and model keys are optional. Each extra unlocks rows; none of them blocks the run. A beginner who runs into a Docker error on their first command never runs a second one.
- **Every "why" line carries an evidence tag.** The tags are `[fact]` (legal and API facts), `[studies]` (correlational research) and `[convention]`. This teaches the user and keeps us honest, for example: "Repos with install and usage sections tend to get more use [studies]." We never promise stars.
- **No score, no percentage, no "health".** Showing counts per stage is a checklist, not a grade. Stage 5 names people waiting; it never shows a response-rate percentage.
- **AI drafts nothing a beginner would ship unread.**
  - Legal texts come verbatim from GitHub's `GET /licenses/{key}`, with only the year and holder filled in by code.
  - CONTRIBUTING, templates, SECURITY.md and the AI policy are short Linus templates filled with *facts from the repo* (the test command, the default branch, the contact address).
  - The user writes their own one-liner, and Linus checks it.
  - A model-written README is exactly the overclaiming first impression the research warns about.

## MVP for tonight (about 4 hours, one agent)

1. **`src/linus/launchpad.py`** (about 2h including tests). Two parts:
   - A pure `evaluate(snapshot) -> list[Check]` over a `Snapshot` dataclass: repo info, tree, file texts, license, community profile, and open issues/PRs with comments.
   - `snapshot(gh, repo)` fetches those using the existing `GitHub` client, `repos.tree` and `repos.read_file`.
   
   Tests use the in-memory `FakeGitHub` in `tests/conftest.py`, with one fixture per broken state and one "healthy repo" fixture that must come back all ✓ or ?.
2. **`linus ready` in `cli.py`.** Rich output built on the `doctor` `Checks` pattern plus a "Next:" block. Ranking is deterministic: the first ✗ in stage order. Stages 1, 2, 4 and 5 are fully offline-testable.
3. **`--draft`.** Templates, the license fetched via the API, a no-overwrite guard, and clone detection via `git remote get-url origin`.
4. **`--run`.** Reuses `sandbox.pytest` and the repo image that `linus init` builds, with the test command limited to pytest invocations tonight. If Docker is missing, the row shows ?, not ✗. The sandbox call is mocked in tests.
5. **Optional JEV.** One `jev.ask` with two `Noul` questions (first paragraph, boilerplate). Results are shown as "Linus's reading, p=0.81" and never change ✓/✗. The row is skipped when there is no key.
6. **A copy-honesty test.** It asserts that no check text contains "stars", "viral", "trending" or "guarantee". It is cheap, and it encodes the positioning.
7. **A one-line change to `init`.** It points to `linus ready`, and says bounties pay off once outside contributors have shown up.

**Cut line, in order of what goes first:** the JEV rows, then `--run`.

**Never cut:** the three-outcome model, the single next step, and stage 5.

## Later

- **30 days**
  - Run README `python` and `shell` blocks in the sandbox, with "needs network" detected and shown as ?.
  - A readiness record that `linus receipt` can re-run.
  - `--open-pr` for drafts.
  - Contributor Covenant 3.0 drafted verbatim.
  - Cold-start bounty defaults in the starter `bounty.yml`: no pay on `good first issue`, and paid work only after a merged unpaid PR.
- **60 days**
  - GFI scoring, plus 3–5 drafted candidates for the human to post.
  - Read-only `linus triage`: the existing slop gate run as *recommendations* on open PRs.
  - PR-cap advice, given only once spam is observed.
  - A weekly pulse: first-timers, returning contributors, p50/p90 time to first reply, and stars as a footnote.
  - Release nudges, plus credits from the ledger with consent.
- **90 days**
  - A "ready to show" gate with channel rules and draft linting. It never posts.
  - Funding readiness from a dated `programs.yml` that reports "unknown" when stale, plus an evidence packet.
  - Scorecard results read and explained.

## How it uses what Linus already has

- **GitHub client.** Retries, rate-limit handling, and offline `FakeGitHub` tests come for free.
- **`repos.py`.** `tree`, `read_file` and `dependencies()` already find the test tooling and dependencies.
- **Sandbox and per-repo image from `init`.** These make "the docs are true" something we *verify*, which is the single thing no existing tool does. The no-network policy, mounts and limits stay unchanged.
- **JEV.** It fits the "route and flag" rule exactly: typed yes/no questions with a probability, one request per run, about $0.0001.
- **Bounty engine and ledger.** Stage 5 hands off to them. When the first outside PR is merged, `ready` says "you have a contributor; here is how to reward the next one honestly" and points to `init`. That makes Launchpad the front door to the reward product rather than a side product.
- **Philosophy, unchanged.** Code decides, models flag, and the human commits.

## Success metrics

Linus has no telemetry and shouldn't add any, so we measure by dogfooding and evals, the way the close is measured:

- **Readiness eval (shipped tonight as tests, then run live).**
  - 10 well-run small Python repos should produce no false ✗.
  - 10 seeded-broken fixtures should fail exactly where they are broken.
  - Target: 0 false ✗ on the healthy set.
- **Time to green.** On a fresh repo, stages 1–4 should go from first run to all ✓ in under 60 minutes of user work, measured with 3–5 real first-time maintainers.
- **Comes back.** Those testers re-run `ready` within 7 days without being prompted.
- **Outcomes at 90 days for their repos.** First outside merged PR, first-timers who return, and median time to first human reply. Stars are tracked but are never the goal.

## Biggest risks

1. **It feels like a grader, and the newcomer quits.** Mitigations: one next step, people instead of percentages, a mentor tone.
2. **Health theatre**, where ✓ means "file exists". Mitigations: every ✓ says how it was verified; presence-only checks read "present, not verified"; CONTRIBUTING is checked against the real test command.
3. **Running code.** `--run` only executes the maintainer's own default branch, in the existing hardened sandbox with no network. Tests that need secrets or network show ?, never ✗.
4. **Pushing money too early.** Launchpad never suggests bounties before an outside PR has been merged.
5. **Scope creep tonight.** The cut line above is explicit. The PM should hold me to it, but not cut the verified test run unless time actually runs out, because it is the reason this is *Linus* and not another linter.

## Round 2: project manager's rebuttal

# Round 2: Project Manager

## 1. Where the AI designer is right

- **Three outcomes, each saying how.** Every check ends as ✓ (saying how it was verified), ✗ or ?. That handles my "checklist theatre" risk better than my plan did. My "unknown" for vulnerability reporting was one case; the designer made it the rule. A missing token, key or Docker gives ?, never ✗.
- **One next step.** A beginner acts on one thing. My "next three" moves to `--all` and `--json`.
- **No stage ladder.** My Draft to Ready-to-reward labels are a grade in disguise, and the do-not-build list rules out composite health scores. I keep only the bridge: once an outside PR is merged, one line points to `linus init`.
- **Who counts as an answer.** I counted anyone but the author or a bot, which includes a drive-by "+1". The designer counts only OWNER, MEMBER or COLLABORATOR, and the evidence agrees: maintainer comments are the strongest retention predictor (Hao 2026, preprint), and expert involvement predicts newcomers solving good first issues (Tan 2023).
- **`--run` belongs tonight.** I made it a stretch and cut it first. The synthesis ranks it lever 1 and edge 1, and the parts exist: `GitHubSource._sync` clones with the token kept out of argv, `LocalSource.export` writes the tree at a SHA, and `sandbox.pytest` returns pass, fail or error. Error maps to ?, fail to ✗.
- **Verbatim license text** from `GET /licenses/{key}` once the human names the SPDX id. I was too strict; code fills only the year and holder.
- **Evidence tags and the copy-honesty test.** Ten minutes of work that encode the positioning.
- Good-first-issue scoring waits, and `init` gains a pointer to `ready`.

## 2. Where I still disagree

**a. "First ✗ in stage order" buries people.** A week-3 repo missing one topic, with a newcomer waiting six days, would get "Next: add a topic". In the synthesis, responsiveness is lever 2 and the first screen lever 3. Newcomers whose first issue is fixed are about twice as likely to stay, and only 39.6% of contributors whose PR stalled return. A topic can wait a week; a person can't. My rule stays deterministic: (1) someone waiting past your promise, (2) a missing license [fact], (3) the first ✗ in stage order.

**b. A declared promise, not "no reply yet".** The judge found no data behind 48h, two business days or 72h, and recommends a declared promise with outlier alerts (open question 5). Everyone waiting is listed oldest first; only those past `--promise` (default 72h, labelled as a default) become Next.

I also correct my opening: the promise lives in `.linus/repos/<slug>/ready.json`, not `repo.json`. `repos.register` overwrites the whole record, and `manage.overview` turns every `repo.json` without a run into "run the first close ... --comment", which would push the bounty product onto a repo with no contributors.

**c. Two trust checks the designer dropped:** CI runs the tests (a workflow file contains the test command), and at least one release or tag. Both are lever 8: releases go with about 1.49× weekly stars (Borges & Valente), and curated lists expect stable, active projects. One extra API call.

**d. Warn when `bounty` sits on a `good first issue`.** The judge settled this on verified 2026 evidence (curl, Hacktoberfest, LLVM). It is one label comparison on data we already fetch, and it is the honest link to the money side.

**e. `--draft` writes where the user says.** Detecting a clone and writing into the working tree is a write nobody asked for. `--draft DIR` is explicit: the default is `.linus/repos/<slug>/drafts/`; if DIR is a git clone, its `origin` must be OWNER/REPO; nothing is overwritten. The designer's `git diff` loop still works (`--draft .`), and the user commits under their own name.

**f. Without a token, the loop runs out.** GitHub allows 60 unauthenticated calls an hour. Counting comment fetches, a run is about 20 calls, not 15, so "re-run until green" stops after three runs. `ready` prints the calls used and recommends a read-only fine-grained token.

## 3. Revised MVP for tonight

```
linus ready OWNER/REPO [--all] [--json] [--promise 72h]
                       [--run] [--draft DIR [--license SPDX]]
```

| Stage | Checks (✓ with how, ✗ with fix, ? with reason) |
|---|---|
| 1 Find it | Description; 1–20 lowercase topics; README H1 and first paragraph; install section; usage code block; relative links and images resolve; README under 500 KiB |
| 2 Allowed to use it | `license.spdx_id` from the repo object is in an embedded OSI list; `NOASSERTION` explained |
| 3 Can run it | Test command found (pyproject, CI or CONTRIBUTING); CI runs it; a release or tag exists; with `--run`, tests pass on a clean checkout |
| 4 Can contribute | CONTRIBUTING contains the real test command; issue and PR templates; code of conduct (if any) names a real contact; SECURITY.md or private reporting (? without admin); no `bounty` on a `good first issue` |
| 5 Gets an answer | Newcomer issues and PRs (`author_association` FIRST_TIMER, FIRST_TIME_CONTRIBUTOR, NONE or CONTRIBUTOR), active in 90 days, with no OWNER, MEMBER or COLLABORATOR comment; oldest first, past-promise marked |

**Output:** one line per stage with counts, then **Next**: what is wrong, why (with its evidence tag), and the exact fix. No score.

**`--run`:** clone through `GitHubSource`, export the default-branch head, and run the found pytest command's targets in the repo image. If there is none, build it with `repos.dependencies` and `repos.build_image`, the path `init` uses, minus labels and rules. Record `{sha, image id, command, outcome, counts, date}` in `ready.json`. No Docker or base image gives ?.

**`--draft`:** CONTRIBUTING (setup, the real test command, review promise, AI-use line), a PR template with a test plan and disclosure line, an issue template, SECURITY.md, and the license if `--license` is given. No model text. The only network call is `/licenses/{key}`.

**Code:** `src/linus/launchpad.py` with a `Snapshot` dataclass; `snapshot(gh, repo)`, GETs only (repo, README, tree, at most 5 file reads, releases or tags, open issues, comments for at most 20 newcomer items, one page of closed PRs); a pure `evaluate(snap, promise, now) -> list[Check]`; and `next_step(checks)`. The typer command goes in `cli.py`.

| Time | Work |
|---|---|
| 0:00–1:15 | `snapshot`; `FakeGitHub` gains description, topics and license on the repo, `/readme`, `/releases`, `/tags`, closed pulls, and `author_association` and `created_at` on issues and comments; stages 1–4 |
| 1:15–2:15 | Stage 5, ordering, rich output, `--json`, `--all` |
| 2:15–3:10 | `--run`, sandbox mocked in tests |
| 3:10–3:50 | `--draft` |
| 3:50–4:00 | `status` line from `ready.json` ("as of <date>"), `init` pointer, README section |

JEV checks go in only if time remains; I expect it won't.

**Cut order:** JEV, the `status` line, the `--draft` extras (keep CONTRIBUTING and the PR template), `--draft`, then `--run`. **Never cut:** the read-only checks with three outcomes, the Next ordering, stage 5, and offline tests.

**Done when tests show:**
- A default run sends only GETs (asserted on `FakeGitHub.requests`) and writes only under `.linus/`.
- It runs with no token, keys or Docker; `--run` without Docker shows ? and exits 0.
- A bare repo gives Next = license; a healthy fixture gives no ✗.
- A newcomer past the promise outranks every file check.
- Comments from bots, the author or non-members never count as an answer.
- No check text matches "stars", "viral", "trending" or "guarantee".
- `--draft` never overwrites, refuses a clone of another repo, and makes no GitHub writes.
- The existing suite stays green.

**Out tonight:** any GitHub write (`--pr`, topics, settings); running README quickstart blocks (only the test command runs); model-written text; scoring or drafting good first issues; PR-cap advice; launch, traffic and funding features; code-of-conduct text; non-Python test commands (shown as ?).

## Round 2: AI designer's rebuttal

# Round 2, AI designer: concessions, holdouts, revised MVP

## 1. Where the PM is right

- **Cut `--verify` first.** The code supports this.
  - `sandbox.pytest` needs a local tree, and today only `source.py` clones repos.
  - Until `linus init` has run, the image has none of the repo's dependencies, so a beginner's tests would fail on ImportError.
  - A false ✗ on day 0 does more harm than a missing row. Tonight that row reads "? tests not run by Linus".
- **Use `--write DIR`, not silent writes into the working tree.** An explicit path is more honest. Running `--write .` inside a clone still gives the user a `git diff` to review.
- **No LICENSE or code-of-conduct text from us.** GitHub's "Add file → LICENSE → Choose a license template" fills in the year and name, commits under the user's own identity, and GitHub's license detector recognises the result. We link to it.
- **Also accepted:**
  - the stage label, which is a milestone, not a grade;
  - a `--promise` the maintainer sets (Q5);
  - CI and a release as trust checks (lever 8), ranked low;
  - the bounty-on-good-first-issue warning, which is cheap, verified and a natural bridge to `init`;
  - `--json`;
  - a one-line summary in `status`.
- **Corrections to both openings:**
  - `repos.py` does not find a test command; `dependencies()` returns requirements. Detecting the test command is new code: CI `run:` lines first, then the pytest config in pyproject, then a `tests/` folder.
  - `GET /repos/{o}/{r}` already returns `description`, `topics` and `license.spdx_id`, so no `/license` call is needed.
  - GitHub already enforces lowercase topics and a limit of 20, so the only topic check worth running is "at least one".

## 2. Where I still disagree

1. **Who counts as a reply.**
   - The PM counts any comment that isn't from the author or a bot. Under that rule, a stranger's "+1, same here" marks the issue answered, and the person most at risk drops off the list.
   - Lever 2 says maintainer comments are the strongest retention predictor. The synthesis's note on response thresholds adds that "the stronger evidence is about who answers".
   - **Rule:** a reply is a comment or a PR review by an OWNER, MEMBER or COLLABORATOR. Reviews must count: one false "you ignored @newdev" costs trust in every other row.
2. **People waiting come first.** Lever 2 ranks above the first screen and the license. Only 39.6% of contributors whose PR stalled come back. A missing badge can wait; a person may not. Anyone past the promise is item 1, ahead of the license.
3. **"?" is a first-class outcome everywhere** (lever 1: "never fail"; Q3). It covers:
   - a 403;
   - an SPDX id not on the embedded OSI list;
   - hitting the rate limit mid-run;
   - a non-Python repo;
   - no JEV key;
   - no Docker.

   A "?" never shows as a failure and never lowers the stage. Every ✓ says how it was established, for example "README has `## Installation` with a `pip install` block". That is the defence against the `health_percentage` theatre the synthesis warns about.
4. **Evidence tags and a copy test.** The synthesis caught our own researchers overclaiming ("+289 stars", "better than 95%").
   - Every "why" line is tagged `[fact]`, `[studies]` or `[convention]`.
   - A test of about 20 lines bans `stars|viral|trending|guarantee|popular` and percentages from check text.
5. **Expand one step only.** Show three next steps, but only the first gets the what, the why and the exact fix. Three items with equal weight bring back the 40-item checklist.
6. **`--write` survives longer than JEV.** The core must work without model keys, and beginners won't have one. The synthesis resolution for CONTRIBUTING ("short, repo-specific, machine-verified, day 0") is exactly what `--write` produces.
7. **Our drafts fail our own checks until a human fills them in.** The SECURITY.md draft carries a `TODO(you):` contact line. `ready` flags any `TODO(you)`, and also the Contributor Covenant placeholder `[INSERT CONTACT METHOD]`.

## 3. Revised MVP for tonight

`uv run linus ready OWNER/REPO [--promise 3d] [--all] [--json] [--write DIR] [--verify]`

- **GET only, about 25 calls at most.**
  - A public repo needs no token, no Docker and no keys.
  - Like `doctor`, it prints the API calls left, so a user re-running without a token sees the 60-per-hour limit coming.
  - Without a token it fetches comments for at most 10 items; the rest show as "? 4 more not checked (add a token)".
- **Saves `.linus/repos/<slug>/ready.json`** with the snapshot and the promise.
  - It does **not** call `repos.register`, which would make `status` treat the repo as set up for closes.
  - `status` prints one line per `ready.json`, before its "No repos yet" early return.
- **`init`'s last line** points to `ready` when the repo has no merged PR from an outsider.

| Gate | ✗ when | Tag |
|---|---|---|
| Find | no description; no topics; README missing an H1, prose before the first H2, an install heading with a code block, or a usage code block; a broken relative link or image | fact / studies |
| Try | no license, or `NOASSERTION` (✓ if the license is on the OSI list, otherwise ?); no Python test command found | fact / convention |
| Trust | no CI workflow; no release or tag; neither SECURITY.md nor private reporting (? on a 403); a placeholder left in a file | convention / studies |
| Contribute | CONTRIBUTING missing or lacking the detected test command; no AI-use heading; no issue or PR template; no open good first issue; `bounty` on a good first issue | convention / studies |
| Waiting | an issue or PR by an outside, non-bot author in the last 90 days, older than the promise, with no maintainer reply or review | studies |

**Stages.** A "?" never blocks a stage.

1. **Draft.**
2. **Ready to try:** the README and license checks pass.
3. **Ready for contributors:** stage 2, plus a test command, a CONTRIBUTING that contains it, the templates, and nobody overdue.
4. **Ready to reward:** stage 3, plus at least one merged PR from an outsider. The tool then says only "when you want to pay, `linus init`".

```
acme/widgets · main@3f2a9c1 · Stage: Draft → next: Ready to try
 Find ✓4 ✗1 · Try ✗ license, ? tests not run by Linus · Trust ✓2 ?1 · Contribute ✗2
 Waiting: 1 past your 3-day promise

1. Reply to @newdev on #12 "Install fails on 3.13": first issue, 4 days, no maintainer reply.
   Newcomers answered by a maintainer are likelier to return. [studies]
   https://github.com/acme/widgets/issues/12
Then: add a license (GitHub: Add file → LICENSE → Choose a license template) · add an Install section
18 API calls, 42 left this hour. Fix one thing, then re-run.
```

**`--write DIR`** renders from the snapshot and makes no further requests. It writes:

- CONTRIBUTING.md: setup, the real test command, the promise, the AI-use rules, and "good first issues are for learners";
- a PR template with a test plan and an AI disclosure;
- one issue template;
- SECURITY.md.

It skips any file that already exists and ends with "Review, then commit them yourself."

**JEV** makes one `ask` call with two `Noul` questions:

- Does paragraph 1 say what the project is and who it is for?
- Is CONTRIBUTING boilerplate?

The answer appears as "Linus's reading, p=0.81" and never changes a ✓, a ✗ or the stage.

**Tests (offline).** `FakeGitHub` needs about 30 more lines:

- `description`, `topics` and `license` on the repo route;
- `author_association` on issues and comments;
- routes for `/releases`, `/tags`, `/pulls/{n}/reviews` and `/private-vulnerability-reporting`.

The tests assert that:

- every request is a GET, and `gh.calls` is 25 or fewer;
- `ready` works with `GitHub("")` and never touches the sandbox;
- a bare repo is Draft, and its next items are license, README and description;
- a healthy fixture has no ✗ and is Ready for contributors;
- a stranger's "+1" leaves the item waiting, while a collaborator comment or an owner review clears it;
- an overdue person outranks a missing license;
- a 403 gives ? and leaves the stage unchanged;
- `--write` makes no requests, never overwrites, includes the test command, and its own `TODO(you)` fails the placeholder check;
- the copy test passes and the existing suite stays green.

**Order:**

| Until | Work |
|---|---|
| 0:30 | fakes and fixtures |
| 1:45 | `launchpad.py`: `gather()` plus a pure `assess(snapshot, promise, now)` |
| 2:30 | the CLI, plus the `status` and `init` lines |
| 3:15 | `--write` |
| 3:40 | JEV |
| last | `--verify`, only if everything is green |

**Cut order:** `--verify`, then JEV, then `--write`.

**Never cut:**

- GET-only;
- the three outcomes;
- the maintainer-reply rule;
- people waiting first;
- the stages;
- the copy test.

**Out tonight:**

- any write to GitHub;
- LICENSE or code-of-conduct text;
- READMEs written by a model;
- running README blocks, or a sandbox with network access;
- drafting good first issues;
- launch, funding and traffic features;
- test detection for languages other than Python;
- telemetry.

Grounding files read: src/linus/cli.py, src/linus/github.py, src/linus/repos.py, src/linus/sandbox.py, tests/conftest.py.
