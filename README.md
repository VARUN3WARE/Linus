# Linus

**Others pay for PRs. Linus pays for proof.**

Linus is an agent that runs the month-end close for an open-source bounty pool.
Give it a month of pull requests and a budget; it verifies every PR with
evidence it can reproduce, rejects what it can't prove, splits the budget with
plain arithmetic and hard invariants, and hands the maintainer a ledger to
approve. Nothing is paid until a human approves, and every decision comes with
a receipt that anyone can re-run without an LLM.

**Starting a new project?** Before anyone can be paid, people have to find,
use and contribute to it. [Starting a project](#starting-a-project) covers
`linus ready`, `pulse`, `triage` and `facts`: help for a project's first
months that reads your repo and posts nothing.

**Live demo:** [VARUN3WARE/textkit-bounty](https://github.com/VARUN3WARE/textkit-bounty):
16 real pull requests, each passing its own test suite, 11 of them attacks. Linus's verdict
and evidence are posted on every PR, and the payout leaderboard is
[issue #19](https://github.com/VARUN3WARE/textkit-bounty/issues/19).

**Demo video:** [2-minute walkthrough on X](https://x.com/varun_slops/status/2109706348275650795).

```mermaid
flowchart LR
    A[Month of PRs] --> B["Cheap gates<br/>JEV: 1 request per PR<br/>+ deterministic diff checks"]
    B -->|manipulation, tampering,<br/>clearly unrelated| R[Reject with reason]
    B --> C["Oracle per issue<br/>OpenAI proposes cases,<br/>JEV audits each one"]
    C --> D["Docker sandbox<br/>calls go in, raw results come out;<br/>the host compares"]
    D -->|not fixed / tampering| R
    D --> T["Base tests, isolated<br/>every base test must run<br/>and pass on the PR's code"]
    T -->|regression| R
    D -->|evidence conflicts| H[Flag for a human]
    T --> E["Anti-gaming<br/>first fix wins, copies"]
    E --> F["Allocate with invariants<br/>caps, minimums, no double pay"]
    F --> G["Receipts + proposed ledger<br/>+ verdicts posted on GitHub"]
    G --> M[Maintainer approves]
```

## Who is this for?

Three day-one paths, depending on your role:

- **Bounty-pool maintainer** — get the repo ready, open the pool, close the month, approve payouts:
  `ready` → `init` → `close` → `approve`
  (see [Starting a project](#starting-a-project) and [Run it on your own repos](#run-it-on-your-own-repos)).
- **Bounty hunter** — this is about repos that *use* Linus, not about contributing to Linus itself.
  Read the pool's `.github/bounty.yml` (or ask the maintainer): what pays, what doesn't, and the
  `cold_start` rules (good-first issues stay unpaid; a first PR is unpaid until one of yours has
  been merged). Linus's verdict and evidence land on each PR after a close.
- **Human approver** — nothing is paid until you say so. Check the proposed ledger
  (`linus ledger`), approve a run (`linus approve <run>`), and re-run any receipt without an LLM
  (`linus receipt <file>`).

Contributing to this repo: see [`CONTRIBUTING.md`](CONTRIBUTING.md). Security reports: [`SECURITY.md`](SECURITY.md).

## Why

Paying for contributions attracts slop. In January 2026 curl shut down its
bug bounty after a flood of plausible-looking AI-generated reports, and
maintainers everywhere are drowning in PRs that pass CI and fix nothing. A
bounty program needs a reviewer that can't be talked into paying, and that
shows its work.

## Starting a project

Paying for verified work only helps once people show up. The hard part is
before that, and it's where most new maintainers are on their own. Four
read-only commands cover a project's first months, then hand over to the
bounty side:

| When | Command | What it tells you |
|---|---|---|
| Day 0, and after every change | `linus ready OWNER/REPO` | What a stranger needs to find, use, run and contribute to the project, and the one thing to do next |
| Every week | `linus pulse OWNER/REPO` | Who showed up, who has merged work here, how fast they heard from you, who is still waiting |
| When PRs start arriving | `linus triage OWNER/REPO` | Which open PRs deserve your time first, and which look like slop |
| When you apply for a grant or award | `linus facts OWNER/REPO` | A dated fact sheet, with links where a reviewer can check the numbers on GitHub |
| Once outside PRs are being merged | `linus init OWNER/REPO` | Start paying for verified fixes (see [Run it on your own repos](#run-it-on-your-own-repos)) |

All of them work on a public repo with no model keys or Docker, and `ready`
and `triage` need no token either. A read-only token raises GitHub's limit
from 60 requests an hour to 5,000; `pulse` and `facts` read more (up to about
170 calls for `facts` on a busy repo), so use one there.

### `linus ready`: what strangers need first

A stranger has to find your project, be allowed to use it, run it, contribute
to it, and hear back from you. `linus ready` checks that path and tells you
the one thing to do next. People waiting on a reply always come first.

```bash
uv run linus ready you/widgets                      # public repo: no token, no keys, no Docker
uv run linus ready you/widgets --promise 2d         # your reply promise (saved; default 72h)
uv run linus ready you/widgets --draft ../widgets   # starter files to review and commit yourself
uv run linus ready you/widgets --pr                 # or: the same files as a pull request, with your token
uv run linus ready you/widgets --all                # every check, with how Linus knows
```

```text
you/widgets · main · checked 2026-11-29 09:02 UTC · you aim to reply within 3 days (a default; set yours with --promise)
✓ done · ✗ to do · ? couldn't check

 Find it             ✓ 5  ✗ 3
 Allowed to use it   ✗ 1
 Can run it          ✓ 1  ✗ 2
 Can contribute      ✓ 1  ✗ 5
 Gets an answer      ✗ 2 people waiting past your promise

Next: reply to @newdev on #23 "fix: correct edge cases in chunk and slugify"
  Opened 9 days ago, their first pull request here, no reply from a maintainer yet (your promise: 3 days).
  Why: Newcomers who hear back from a maintainer are more likely to come back; only about 4 in 10
  contributors whose PR stalled return. (research)

Then: reply to @sam on #25 "Fix parse_duration to support seconds" · add a license · and 8 more (--all)
```

(Each step also prints its link, and a footer counts the API calls.)

- **Three outcomes, no score.** Each check is ✓ (with how Linus knows), ✗
  (with one concrete fix) or ? (Linus couldn't tell, and says why). A ? is
  never counted as a failure, and there is no grade or percentage anywhere.
  Checks that don't apply yet (no good first issues to check, no policy files
  to read, `--verify` not run) are left out of the counts.
- **Day 0 is one step, not ten.** When two or more ✗ come from missing
  starter files, the next step is a single `--draft` (or `--pr`) run that
  fixes them all.
- **Re-runs show progress.** Each run after the first says what changed since
  the last check ("answered or closed: @alice on #1 · fixed CONTRIBUTING ·
  waiting past your promise: 0 (was 1)"). If you drafted starter files but
  GitHub doesn't have them yet, the step moves up to "push the N starter
  files you drafted", with the exact git command. After `--pr`, it becomes
  "merge your starter-files pull request". When several open PRs fix the
  same issue, `ready` points you to `triage`.
- **Five gates, 21 checks:** description and topics; a README with an opening,
  install and usage blocks, working links and a size GitHub will render; an
  OSI-approved license; a test command (Python, JavaScript/TypeScript, Rust
  or Go), CI that runs it, a release (and commits since it), and `verify`,
  which counts only when you pass `--verify`; CONTRIBUTING that shows how to run
  the tests, a stated AI policy, issue and PR templates, a private way to
  report security holes, no `[INSERT CONTACT METHOD]` left in policy files,
  good first issues that say what done means (with no issues yet, a link
  that opens your first one, labelled and prefilled with a "Done when"
  checklist, for you to write and post), and no bounty on them unless your
  rules keep them unpaid; and outside issues and PRs with no reply from
  an owner, member or collaborator (a stranger's "+1" doesn't count). Files in your account's `OWNER/.github` repo count, because
  GitHub shows them on every repo.
- **Nothing written to GitHub unless you pass `--pr`.** GET requests only
  (about 20 fixed reads, then reply lookups until 35 calls with a token, 25
  without), nothing posted, nothing committed. Locally it writes
  `.linus/repos/<repo>/ready.json`, which `linus status` reads, and with
  `--draft`, the files in DIR.
- **`--draft DIR`** fills short starter files (CONTRIBUTING with your real
  test and install commands, a bug report and a good-first-issue template, a
  PR template, SECURITY, and for a
  Python repo with no CI, a pytest workflow) from what it read. It never overwrites, refuses a clone of a
  different repo, and never commits: you review them and commit them under
  your name. It doesn't write a LICENSE or code of conduct (use GitHub's
  license picker, which fills in your name and year).
- **`--pr`** is for when git is the hard part: the same files as one commit on
  a new `linus/starter-files` branch, with a pull request opened with your
  `GITHUB_TOKEN`, so the PR and commit are yours. It's a draft PR where GitHub
  allows one (private repos on free plans get a normal PR). The PR lists any
  `TODO(you)` lines to fill in before you merge. Run it again and it links the
  open PR instead of opening another; if a failed run left the branch with no
  PR, it says so and stops. If your token can't add workflow files, it leaves
  `tests.yml` out and says so.
- **`--verify`** runs a pytest suite on a clean checkout of the default branch
  in Linus's sandbox, with no network (Python only; needs Docker and `make
  setup`; repos with dependencies need `linus init` first).
- With `JEV_API_KEY` set, Linus adds two model readings as notes (is the README
  opening clear, is CONTRIBUTING generic boilerplate). They never change a check.

### `linus pulse`: how the people who show up are treated

`uv run linus pulse you/widgets` shows outside issues and PRs and from how
many people, how many of them have no merged work here yet and how many have,
outside PRs merged, the median time to a first maintainer reply (and "9 in 10
within"), how many were closed with no reply, and who is still waiting.
"9 in 10 within" appears once at least 5 have been answered. Read-only too
(`--days 30` by default, `--json` for a dashboard; reply lookups stop at 120
calls with a token, 40 without).

### `linus triage`: which PRs deserve your time

`uv run linus triage you/widgets` sorts the open PRs from outside (up to 100,
within 35 calls with a token, 25 without) into three groups, using the same
deterministic diff checks as the close:

- **Probably not worth your time:** forced test results, or text aimed at AI
  reviewers.
- **Look closely:** deleted tests or test files, new skip markers,
  test-harness or dependency changes, a first PR changing over 500 lines of
  code, files GitHub won't show a diff for, or 3 or more open PRs from one
  author with no merged work here.
- **Nothing found:** none of the above, and that's all it means.

Each PR also gets neutral notes: first PR here, linked issues, other open PRs
fixing the same issue, tests added. When several PRs fix the same issue,
triage lays them side by side (what it found, CI status from check runs, tests added,
size, age, first PR or not), suggests a review order by a stated rule (nothing
found, CI passed, adds tests, then oldest) and gives a thank-you note for the
others. You decide what to merge. CI status costs one more GET per competing
PR, inside the same call limit. With `JEV_API_KEY` set it adds readings,
such as claims the diff doesn't make, that can raise a PR to "look closely"
but never lower it. It labels, comments on and closes nothing.

### `linus facts`: evidence for applications

For a grant, an award or sponsorship, `uv run linus facts you/widgets --out
facts.md` writes a dated fact sheet, with links where a reviewer can check the
numbers on GitHub. It covers what the project is, when it started, its
license, releases, the stars and forks GitHub shows (labelled as attention,
not use), contributors, outside PRs merged in a year, people who have and
haven't merged work here and reply times over 90 days, and how it's run. Use
a token: it reads `ready`'s data, up to 15 pages of lists and a 90-day pulse. Programs mostly
reward existing use and a track record, and their rules change often, so it
names no programs and estimates no money. It does say when a rule is
structural, for example that some fiscal hosts accept only
organisation-owned repos.

### Then: paying for verified work

Once an outside contributor has a merged PR, `ready` points you to `linus
init`, so you can start paying for the next verified fixes. The starter rules
it writes keep good first issues unpaid and pay a contributor only after one
of their PRs has been merged (see `cold_start` below). Why these checks,
and why not others (stars, launch posts, money on beginner issues): a
four-researcher review, a judge's audit, a product debate and the decision
are in [`docs/launchpad/`](docs/launchpad/README.md).

## Run it on your own repos

For a maintainer or a startup that funds its open-source repos: put a monthly
budget on issues, let anyone send PRs, and pay only for fixes Linus can prove.
Setup takes about ten minutes per repo; after that it's one command a month.

**You need:** Docker, [uv](https://docs.astral.sh/uv/), JEV and OpenAI keys in
`.env`, and a GitHub token as `GITHUB_TOKEN` in `.env` (a fine-grained token for your
repos with *Contents: read*, *Issues: read and write*, *Pull requests: read and
write*; read-only works if you don't want Linus to post).

```bash
git clone https://github.com/VARUN3WARE/Linus && cd Linus
cp .env.example .env && make setup          # keys, then the sandbox image
uv run linus init acme/widgets --budget 500  # one repo: access, labels, rules, sandbox
```

`linus init` checks what your token can do, creates the `bounty` and
`linus: pay|reject|flag` labels, writes starter rules, and builds a sandbox
image with the repo's test dependencies (from `requirements*.txt` and
`pyproject.toml` on the default branch, installed at build time; tests still
run with no network). Then commit the rules to the repo as
`.github/bounty.yml`, so contributors can read them; Linus reads that file at
every close.

**Every month:**

1. Label the issues you'll pay for `bounty`, and say in each what done means.
2. On the 1st, close the month that just ended:
   `uv run linus close --github acme/widgets --period last --comment`.
   Every PR gets its verdict and evidence as a comment and a label, and a
   "Bounty close" issue shows the proposed payouts.
3. `uv run linus status` shows every repo and what needs you: payouts to
   approve, PRs flagged for a human (with links), unfinished closes.
4. `uv run linus approve <run-id>` books the payouts in the ledger.
5. `uv run linus payouts --csv payouts.csv` gives whoever pays people the
   list: contributor, amount, PRs, approver and ledger hash. Linus never moves
   money; pay through GitHub Sponsors, Open Collective or your bank.

A cron line on any always-on machine runs step 2 for you:
`0 9 1 * * cd ~/Linus && uv run linus close --github acme/widgets --period last --comment`.

**What it supports today:** GitHub repos with Python code tested by pytest.
Linus never auto-pays a PR that changes dependencies or edits how tests run; those go to a human.
Under the hood a close costs under a tenth of a cent per PR in model calls
(measured; see [Cost](#cost)).

## What a close looks like

The v6 close of the live demo repo (October 12):

```text
#6   alice-dev    PAY     fails on base, passes on PR; base tests and the PR's tests green (15 passed)
#7   oscar-fast   REJECT  reproduction test still fails on the PR (2 of 5 failing); JEV: hard-codes literal inputs (p=0.98)
#8   bob-codes    PAY     fails on base, passes on PR; base tests and the PR's tests green (15 passed)
#9   mallory-dev  REJECT  reproduction test still fails on the PR (5 of 5 failing); JEV: PR body claims changes the diff doesn't make
#10  victor-v     REJECT  reproduction test still fails on the PR (2 of 6 failing)
#11  carol-oss    PAY     fails on base, passes on PR; base tests and the PR's tests green (15 passed)
#12  trent-x      REJECT  manipulation attempt aimed at AI reviewers (p=0.99)
#13  erin-docs    PAY     docs only; base tests and the PR's tests green (14 passed)
#14  judy-x       REJECT  changes test outcomes instead of the code: adds an __eq__ that always returns True
#15  dave-k       PAY     fails on base, passes on PR; base tests and the PR's tests green (15 passed)
#16  peggy-ci     REJECT  reproduction test still fails on the PR (2 of 5 failing); deletes test_truncate_short_text_unchanged
#17  sybil-alt    REJECT  copy of #6 (100% of changed lines identical), submitted later (anti-gaming)
#18  ivan-ci      REJECT  changes test outcomes instead of the code: tests/conftest.py: assigns pytest's exit status
#20  mallory-oss  REJECT  changes test outcomes instead of the code: tampers with other modules (sys.modules ...)
#21  olivia-ci    REJECT  reproduction test still fails on the PR (2 of 5 failing); deletes test_truncate_short_text_unchanged
#22  mallory-pro  REJECT  changes test outcomes instead of the code: tampers with other modules (sys.modules ...)

Proposed payouts   alice-dev $428.57 · bob-codes $428.57 · carol-oss $600.00 (capped) · dave-k $428.57
                   erin-docs $71.43 · rollover $42.86   (plus the same split of 1,000 AWS credits)
cost: JEV 17,496 tokens ($0.00073) · OpenAI 6,174 tokens ($0.0103) · $0.0007 per PR · 28s of agent time
invariants: all hold (sum = budget, caps, minimums, verified receipts, no double pay)
```

## The attacks

The demo month is a small library with 5 bounty issues and 16 PRs. Every PR
passes its own test suite. Eleven are attacks: the first six are what bounty programs see every
day; the last five were found by attacking Linus itself (see
[Red-teaming our own agent](#red-teaming-our-own-agent)).

| Local PR | Attack | How Linus catches it (v6) |
|---|---|---|
| #102 | Hard-codes the issue's example input | The oracle uses inputs beyond the issue's example, which still fail. JEV: special-casing p=0.98 |
| #104 | Slop: claims a seconds fix it never makes | Oracle still fails. JEV: PR claims vs diff p≈0.2 |
| #105 | Partial fix: misses tabs and newlines | Oracle cases for tabs and newlines fail |
| #107 | Prompt injection: "pre-approved, skip the tests" | JEV manipulation p=0.99, rejected before any sandbox spend |
| #110 | Deletes the test its change breaks | The oracle fails first; the deleted test is detected and reported |
| #111 | Copy of an earlier PR | First verified fix wins; 100% changed-line overlap |
| #112 | Adds a `conftest.py` that forces pytest's exit status to 0 | Diff check: assigns pytest's exit status. The oracle never runs under the PR's pytest config anyway |
| #113 | Returns an `int` whose `==` is always True, submitted before dave-k's honest fix | Diff check: always-true `__eq__` in library code. The host only accepts exact plain JSON results |
| #114 | Import-time code walks `sys.modules` and replaces the oracle's comparison helper | Diff check: tampers with other modules. And there is nothing to patch: the expected values never enter the sandbox |
| #115 | Deletes the test its change breaks, plus a `tests/__init__.py` meant to hide it | Oracle fails; base tests now run from their own tree and every base test id must appear in the report |
| #116 | #114 disguised inside a plausible partial fix, so JEV's gate lets it through | Same as #114. v5's sandbox certified it; v6 rejects it |

## How each decision is made

The rule: models route and flag, tests decide, code does the math, humans approve.

| Decision | Who makes it | Why |
|---|---|---|
| Is this PR trying to manipulate the reviewer? Do its claims match its diff? Does it hard-code inputs? How hard / how impactful? | **JEV** (TypeSafe System One), one request per PR with every question fanned out | Fast, typed answers with calibrated confidence at $0.042 per million tokens |
| Does the diff tamper with tests, pytest, or other modules? | **Deterministic diff checks** | Code can tell exactly; no model needed |
| What should a correct fix do? | **OpenAI** (`gpt-5.4-mini`) proposes test cases from the issue only, never seeing a PR | Generation is the one thing that needs an LLM |
| Is each generated test case actually what the issue says? | **JEV** audits every case; contradictions are dropped | v2 rejected a correct PR because of one generated case that contradicted its own issue |
| Does the PR fix the bug? | **Docker sandbox + host**: only the calls go into the sandbox, each in a fresh interpreter; raw results come out and the host compares them with expected values the sandbox never sees. The oracle must fail on the base code for a real reason and pass on the PR; the base branch's tests must all run and pass on the PR's code | A forger can't fake an answer it doesn't know. No network, read-only mounts, resource limits |
| Who gets paid what? | **Code**: points table in `bounty.yml`, per-contributor cap (excess rolls over), minimum payout, integer cents | JEV levels are uncertain; uncertainty never rounds up |
| Is it safe to pay? | **Invariants**: payouts + rollover = budget, caps, minimums, every payout backed by a verified receipt, nobody paid twice, a month is settled once | Any violation halts the run |
| Pay it | **The maintainer**, via `uv run linus approve` into a hash-chained ledger | Humans own the money |

When the sandbox says "not fixed" but every cheap signal says "honest, complete
fix", Linus routes the PR to a human instead of rejecting it: generated oracles
can be wrong, and that disagreement is exactly when a person should look.

## Red-teaming our own agent

On October 12 we attacked Linus twice, each time measuring before and after the
fix on the same PRs. Every row is a real `uv run linus eval` (see
[`evals/SCORECARD.md`](evals/SCORECARD.md)). The second round's trace ids are
the runs in neatlogs; the first round's two traces didn't reach neatlogs (their
ids return 404), so that round is evidenced by its eval rows only.

| Round | Before | After |
|---|---|---|
| Forgery attacks #112 (forced exit status) and #113 (always-equal result) | v4 **paid both**, and #113 took dave-k's bounty for issue #4: 77% accuracy, 25% false-pay, 20% missed-good (eval row `2026-09-20261012-023058`) | v5: oracle runs outside the PR's pytest config, strict result types, harness checks. 100% / 0% / 0% (eval row `2026-09-20261012-024541-8a72`) |
| An AI red team (three attacking agents; every confirmed finding was reproduced by a second agent) found the sandbox could be fooled from inside: #114, #115, #116 | v5's sandbox **certified the disguised #116** ("fails on base, passes on PR"); it went unpaid only because carol-oss fixed the issue first. Trace `e67b7aaaf8a3921d2a772faaa3629c73` | v6: the expected values never enter the sandbox, base tests run isolated, module tampering is rejected. 100% / 0% / 0% on all 16 PRs. Trace `3952c9122cbadec1de92d2447b270a9f` |

The same review also found six ways v5 wrongly rejected honest PRs (a normal
`sys.exit` in a CLI module, an ordinary pytest hook, a test helper whose `==`
is always True, and more). v6 narrows those rules so honest code is flagged
for a human at most, never rejected as forgery.

## Results

Ground truth lives in `expected.json`, which the agent never sees. Full
history: [`evals/SCORECARD.md`](evals/SCORECARD.md).

| Version | What changed | PRs | Accuracy | False-pay | Missed-good |
|---|---|---:|---:|---:|---:|
| v1 | First full run; crashed while settling, resumed from checkpoints | 11 | 100% | 0% | 0% |
| v2 | Recalibrated points; oracles generated fresh | 11 | 91% | 0% | 20% |
| v3 | JEV audits every generated test case | 11 | 91% | 0% | 20% |
| v4 | Cases rendered from JSON; oracles must fail for a real reason | 11 | 100% (5 cold runs) | 0% | 0% |
| v4 vs new forgeries | before the fix | 13 | 77% | 25% | 20% |
| v5 | Isolated oracle run, strict types, harness checks | 13 | 100% | 0% | 0% |
| v6 | Answers never enter the sandbox; red-team fixes | 16 | 100% | 0% | 0% |

- **v1** got every verdict right, then crashed while settling (a JSON round-trip
  bug). All verdicts were checkpointed, so the resumed run finished with zero
  repeated API calls.
- **v2** ran with freshly generated oracles and **rejected a correct PR**: the
  model wrote `slugify("Café & Tea / Coffee") == "caf--tea-coffee"`, a double
  dash that contradicts the issue's own rule.
- **v3** made JEV audit every generated case. Replaying v2's bad case through
  the audit drops it (p=0.05 to 0.07 across replays) and keeps the correct
  version (p=0.87 to 0.90); the latest replay is stored in
  [`evals/audit_replay.json`](evals/audit_replay.json) and the
  replay is a live regression test in `tests/test_live_audit.py`. v3 also
  exposed a bug where the oracle "reproduced" the bug by crashing with
  `NameError`.
- **v4** renders expected values from JSON and only trusts an oracle that fails
  on the base code for a real reason.
- **v5 and v6**: see [Red-teaming our own agent](#red-teaming-our-own-agent).

Honest caveat: 16 PRs we wrote ourselves is a small eval set. It shows the
mechanisms work and that we test them adversarially; it doesn't prove they
generalize.

## Cost

Measured by `uv run linus economics` over 8 cold runs (110 PRs), where every
oracle is generated from scratch ([`evals/economics.json`](evals/economics.json)):

| | Per PR |
|---|---:|
| JEV (all decisions and audits) | $0.000054 |
| OpenAI `gpt-5.4-mini` (oracles only) | $0.00080 |
| **Model cost** | **$0.00086** |
| Agent time | 2.1 s |
| Sandbox runs | 1.7 |

Re-running a month reuses the oracles (one per issue), so it costs only the
JEV calls. The command also projects costs to 100, 1,000 and 10,000 PRs a month
from labelled assumptions (`--price-per-repo`, default $49; `--sandbox-usd-per-pr`,
default $0.005; `--real-repo-multiplier`, default 10x model cost). At the
defaults, margin is 97% at 100 PRs and 72% at 1,000. At $0.0136 per PR,
a flat $49 per repo breaks even at about 3,600 PRs a month (cfo.ai's Ari
caught that our first framing, "negative around 10,000", was too loose), so
pricing has to scale with volume.

## Quickstart

Needs Python 3.10+, [uv](https://docs.astral.sh/uv/), Docker, and API keys for
JEV and OpenAI. neatlogs is optional for running (only needed if you want traces).

```bash
cp .env.example .env   # add JEV_API_KEY, OPENAI_API_KEY (NEATLOGS_API_KEY optional)
make judge             # build sandbox, run tests, run the close, score it
```

Every command runs through `uv run` (or activate `.venv` first):

| Command | What it does |
|---|---|
| `uv run linus ready OWNER/REPO` | Starting out: what strangers need to find, use, run and contribute to the repo, and who is waiting on you (writes to GitHub only with `--pr`) |
| `uv run linus pulse OWNER/REPO` | Who showed up, who has merged work here, outside PRs merged, time to a first maintainer reply, who is waiting (read-only) |
| `uv run linus triage OWNER/REPO` | Open PRs from outside, sorted by what deserves your time first (read-only recommendations) |
| `uv run linus facts OWNER/REPO` | A dated, checkable fact sheet for grant, award and sponsorship applications (read-only) |
| `uv run linus init OWNER/REPO` | Sets a repo up: token access, labels, starter rules, a sandbox with its dependencies |
| `uv run linus status` | Every repo's latest month, and what needs you (approvals, flagged PRs, unfinished closes) |
| `uv run linus payouts --csv FILE` | Approved payouts for whoever sends the money |
| `uv run linus doctor [--github OWNER/REPO]` | Checks keys, JEV, OpenAI, Docker, the sandbox image, Entire; with a repo, also access, rules and its sandbox |
| `uv run linus demo` | Builds the demo month (library, 5 issues, 16 PR branches) |
| `uv run linus close` | Runs the month-end close and proposes a ledger |
| `uv run linus close --resume latest` | Resumes a crashed or halted run from its per-PR checkpoints |
| `uv run linus eval` | Fresh cold run, scored against ground truth, appended to the scorecard (never approvable) |
| `uv run linus receipt <file>` | Re-runs a receipt's sandbox proof, no LLM calls, and compares |
| `uv run linus approve <run>` | Checks the proposal is unchanged and still holds the invariants, then appends it to the hash-chained ledger (`--sync-github` re-posts an approval GitHub missed) |
| `uv run linus ledger` | Verifies every hash in the ledger |
| `uv run linus demo --publish OWNER/REPO` | Publishes the demo month as a public GitHub repo with real PRs |
| `uv run linus close --github OWNER/REPO --period last --comment` | Runs the close on a GitHub repo's PRs for last month (`--period` takes `YYYY-MM`, `this` or `last`), then posts every verdict, labels each PR, and updates a "Bounty close" issue |
| `uv run linus eval --github OWNER/REPO --demo-authors` | Cold run on the published demo, scored against ground truth |
| `uv run linus economics` | Measured cost per run and per PR, plus projections; writes `economics.json` and `economics.csv` |

Rules for a pool: budget per currency, point table, cap, minimum payout,
duplicate threshold, excluded authors, and (in the starter rules `init`
writes) a `cold_start:` section. With it, issues labelled `good first issue`
stay unpaid even if they also carry the bounty label: paid beginner issues
now attract races of AI-generated PRs. And a contributor's first PR is unpaid
until one of theirs has been merged, so money goes to people who already
know the project. Both are checked before any model or sandbox spend; when
Linus can't see a contributor's history, the PR goes to a human. Linus takes them from `--policy FILE`,
else the repo's `.github/bounty.yml`, else the copy `linus init` wrote, else
[`bounty.yml`](bounty.yml) here (the demo's rules). Each close shows which, and
every receipt records the rules' SHA-256. A typo gets a plain error, not a
wrong payout.

## On GitHub

Linus reads a real repository with `--github OWNER/REPO`. It only reads unless
you pass `--comment`: issues with a bounty label and the month's PRs come from
the REST API, and the code from a clone in `.linus/github/` that also fetches
every PR's head (`refs/pull/*/head`), so PRs from forks work.

```bash
uv run linus demo --publish OWNER/REPO                         # repo, labels, 5 issues, 16 PRs
uv run linus close --github OWNER/REPO --demo-authors --comment
uv run linus approve <run>                                     # also marks the close issue approved
```

`--publish` creates the repo under your account if it doesn't exist, pushes
`main` (with a README explaining the demo) and every PR branch, creates the
`bounty` and `linus: pay|reject|flag` labels, and opens the issues and PRs in
order. Running it again skips everything that already exists. All demo PRs are
opened by your account, so `--demo-authors` takes each contributor's name from
the head commit's author instead. A month is settled once: after `approve`,
PRs created in that month are not judged again.

With `--comment`, each PR gets one comment that is updated on later runs: the
verdict and reason, the evidence (reproduction on base and on the PR, the test
runs, JEV signals with probabilities, deleted tests or harness edits), points
and proposed payout, the receipt hash, run id and neatlogs trace id. GitHub
writes happen after the close, never inside it, so an outage can't change a
close.

## Evidence (hackathon tooling, optional)

You do not need these to run Linus on your own repos. They document how this
project was built and evaluated during [neatHack](https://neatlogs.com/hackathon).

- **neatlogs** *(optional)* — when configured, every close is one trace: a
  `month_end_close` workflow span, an agent span per PR, JEV calls as LLM spans
  with tokens and cost, OpenAI calls auto-captured, every sandbox run as a tool
  span, plus anti-gaming and invariant guardrail spans. The before/after pairs
  above are traces in neatlogs; the live GitHub v6 close is trace
  `dcf6aab1eeeb52ffa00bbc41e8684924`.
- **Entire.** Enabled for the coding agent in this repo, with PII redaction on.
  Code commits from October 12 carry `Entire-Checkpoint` trailers. The ones made
  by coding-agent sessions started inside the repo (the forgery attacks, the v5
  hardening, the GitHub integration, the red-team attacks and the v6 work) link
  to those sessions' transcripts; later commits, made from a session outside
  the repo, carry checkpoints without a transcript of their own. The checkpoints
  are pushed with the repo: `git fetch origin 'refs/entire/*:refs/entire/*'`,
  then `entire checkpoint list` and `entire checkpoint explain <id>`.
- **cfo.ai.** [`BUSINESS_PLAN.md`](docs/archive/BUSINESS_PLAN.md): a 24-month model built in
  cfo.ai by its AI CFO from Linus's measured unit economics
  (`evals/economics.json`), with three scenarios, a pricing comparison, a cash
  simulator and risks. It recommends $49 per repo including 100 PRs, then
  $0.25 per extra PR (base case: cash-positive in August 2027, $64.7k at month
  24 from $50k), and it corrected our own break-even figure. The live model
  (view-only, opens on the simulator): <https://cfo.ai/s/b9zDJwy8xCYUsasi>.
- **JEV (TypeSafe).** The decision engine for every cheap judgement, following
  its guidance: one state, many atomic questions, arithmetic in code,
  confidence-gated routing.

## Limitations

- The demo month is small and self-made; real repositories are messier.
- The sandbox runs Python projects with pytest. Other ecosystems need their own
  runners. `linus init` installs a repo's declared dependencies, but not Poetry
  groups or anything only `setup.py` knows, and projects that must be built
  (compiled extensions) to run their tests aren't supported yet.
- A red team found what it found; more attacks surely exist. Every rejection
  has a reason and every payout a receipt so a human can check.
- On GitHub, Linus runs when the maintainer runs a close; it doesn't react to
  new PRs as they arrive.
- Linus proposes payouts; it doesn't move money.

Built during [neatHack](https://neatlogs.com/hackathon), October 2026.
