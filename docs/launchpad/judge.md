# Judge synthesis: how a new open-source repo wins its first 90 days, and what Linus should build

## 1. Report scores and claim audit

### Scores

| Report | Score | Reasoning |
|---|---|---|
| R1 Foundations and first impressions | **8.5** | Mostly primary, peer-reviewed sources with honest strength labels, and the most precise API table. However, its advice to hold CONTRIBUTING back rests on one correlational finding, and it suggests bounties on good first issues, which R3's evidence argues against. |
| R2 Discoverability and launch | **7.5** | Its channel-rule research and its "attention brings stars, not contributors" framing are both strong. It leans on preprints, a dev.to scrape and one internally inconsistent paper. Much of it covers launch advice, which a CLI can only help with indirectly. |
| R3 Contributor cold start | **8.5** | The most decision-relevant report for Linus (bounties, AI slop, retention), and its 2026 facts check out. Two of its "medium" labels are too generous: a single Medium blog post on review waits and a blog post on bot farms. |
| R4 Recognition, funding, landscape | **8.0** | Program statuses were checked with dates and its tool gap analysis is the best in the set. It contains a few overclaims, such as reaching 100% community profile making a repo "better than about 95% of repos", which is extrapolated from the 5.5% CONTRIBUTING rate alone. Some counts were not verified (24 L1 controls, ~41 MUST criteria). |

### Claim audit (my own searches, 2026-11-29)

| Claim | Source report | Verdict |
|---|---|---|
| StarScout found about 6M suspected fake stars. They give "less than two months" of promotion and then become a liability. | R1, R2, R4 | **Verified.** Matches the arXiv 2412.13459 abstract and the ACM DOI 10.1145/3744916.3764531. |
| Octoverse 2025: about 63% of public repos have a README, 5.5% have a contributor guide, about 2% (1 in 50) have a code of conduct. | R1, R4 | **Verified** on the github.blog Octoverse 2025 post. |
| GitHub 2026 controls: Feb 13 restrict PRs to collaborators; Jun 17 cap open PRs for users without write access; Aug 6 org-level caps; also (Jun 29) restrict issue creation to collaborators. | R1, R3 | **Verified** on GitHub changelog pages and community discussion #199961. The October 2026 exemption entry was not independently checked. R1's "issue-creation limits per press reports" is in fact a primary changelog item. |
| Hacktoberfest 2026: "we're not counting PRs". | R3 | **Verified** (MLH/DEV announcement, 2026-08-19). |
| curl ended its bug bounty on 31 Jan 2026. Confirmed-vulnerability rate fell from above 15% to below 5%; 87 confirmed, more than $100k paid. | R3 | **Verified** (Stenberg's blog, curl PR #20312, The Register, BleepingComputer). |
| FLOSS/fund: "Very new projects or projects with minimal usage are not considered." | R4 | **Verified** (floss.fund/faq). |
| Mozilla MOSS is on indefinite hiatus. | R4 | **Verified** (mozilla.org/moss). |
| Issue templates: resolution time 381 days with none vs 103 days with one. | R1 | **Verified** in the TOSEM abstract. It compares large projects only and is not causal. |
| Code of conduct (Sun et al., ICSE 2026, difference-in-differences) attracts newcomers and reduces drift. | R1 | **Partly verified.** The paper and its DiD design exist (ICSE 2026 program, ACM). I could not confirm the direction and size of the effect from the abstract, so treat it as one study. |
| Show HN 2025: about an 11% chance of passing 10 points. | R2 | **Unverified.** Single blog analysis. |
| ContribAlign (arXiv Oct 2026): 97.3% conflict-checker precision. | R1 | **Unverified.** Single recent preprint; do not cite it in product copy. |
| GitHub will restrict stargazer endpoints to admins and collaborators (Jun 30 2026 changelog, "soon"). | R2 | **Unverified.** This only matters for third-party repos; Linus reads the maintainer's own repo. |

### Flags across reports

- **Contradiction: when to add CONTRIBUTING.** R1 says add it only after contributors arrive, because Qiu et al. found it negatively associated in low-activity repos. R2, R3 and R4 say add it on day 0.
  - **Resolution:** ship a *short, repo-specific, machine-verified* CONTRIBUTING on day 0 (setup, the real test command, review promise, AI policy). Never paste boilerplate. The negative association plausibly reflects boilerplate in dead repos, but this is my reading, not something the papers test.
- **Contradiction: bounties on good first issues.** R1 and R4 suggest small or newcomer bounties on GFIs. R3 shows money on GFIs now triggers AI-agent races (LLVM bans AI on GFIs; Algora anecdotes).
  - **Resolution:** no money on GFIs. Pay only verified work by contributors who already have a merged unpaid PR, or by explicit assignment.
- **Response-time thresholds disagree:** 48h (R4), 2 business days (R1, CHAOSS guideline), 72h (R3). Mozilla's "2 days" has no data behind it. Qiu found speed was *not* significant. The stronger evidence is about who answers and the long tail (75th percentile 117h vs 34h). Linus should let the maintainer set the promise and alert on outliers, not enforce a magic number.
- **Count mismatch:** Best Practices "67 criteria" (R1) vs "~41 MUST" (R4). Both can be true (total vs MUST); this is cosmetic.
- **Hype to avoid in product copy:**
  - "+289 stars in a week" from HN: a mean over AI repos, from a paper whose own tables contradict it.
  - "Better than 95% of repos."
  - Any "best time to post".
  - Second-hand launch stats (R2 already flags that these can be fabricated).
- **Outdated:**
  - Fang et al.'s Twitter study predates the split across X, Bluesky and Mastodon.
  - The 2017 GitHub survey is nine years old.
  - Bounty platforms (Bountysource is dead; IssueHunt and Algora have pivoted or are unclear) should not be named in-product without a dated check.

---

## 2. Ranked levers for the first 90 days

The ranking multiplies evidence strength, impact, and how well a CLI plus the GitHub API plus cheap yes/no models can help. "Det." means deterministic code decides; "JEV" means a typed yes/no model judgement that only flags.

### 1. The docs are true: the quickstart and the test command run on a clean machine
- **Evidence:** documentation is the top pain point (93% have hit bad docs). "Finding a way to start" is a core newcomer barrier (Steinmacher). README install and usage sections correlate with stars. Show HN requires that people can try the project without barriers.
- **Tool:** extract the install, quickstart and CONTRIBUTING test blocks, run them in Linus's Docker sandbox, diff the output against what the README claims, and emit a re-runnable receipt.
- **Det. vs model:** deterministic pass or fail. JEV only picks which code blocks are meant to be runnable.
- **Risk:** sandbox cost; READMEs that need secrets or GPUs (mark them "not runnable", never "fail"); executing untrusted repos (the existing sandbox isolation applies).
- All four researchers independently named this, and no existing tool does it (R4's landscape).

### 2. Human responsiveness to newcomers, measured and nudged
- **Evidence:**
  - Newcomers whose first issue gets fixed are about twice as likely to stay (Zhou & Mockus; full text not read).
  - Maintainer comments are the strongest retention predictor (Hao 2026 preprint).
  - Expert involvement predicts newcomers solving GFIs (Tan 2023).
  - Stalled PRs: only 39.6% of those contributors return.
- **Tool:** a `status` panel showing time to first *human* response (excluding bots and the author), median and 90th percentile, overdue items from newcomers (via `author_association`), and the share of first-timers who return.
- **Det. vs model:** deterministic. An optional JEV "is this reply hostile or dismissive?" check stays local and is shown to the maintainer only.
- **Risk:** guilt-driven burnout. Frame it as "here are 3 people waiting", not as a score.

### 3. A first screen that says what it is, for whom, and how to try it, with description and topics to match
- **Evidence:**
  - Default GitHub search matches only name, description and topics.
  - README structure, images, lists and update frequency correlate with stars (Liu 2022, Wang 2023, Fan 2021).
  - About 3 in 4 developers look at stars, and the first screen is what turns a visit into a star.
- **Tool:** a README lint (H1 plus one-liner, install, usage, a code block, an image, links resolve, 5 badges or fewer, under 500 KiB), a topic lint (20 or fewer, lowercase), and a description check.
- **Det. vs model:** structure is deterministic. JEV answers "does paragraph 1 say what it does and for whom?" and "does the README claim features the code lacks?"
- **Risk:** this is correlational, so don't promise stars. Model-rewritten READMEs that overclaim.

### 4. A license, chosen by the human and present on day 0
- **Evidence:** without a license nobody can legally reuse the code. It is a top-3 popularity feature (Fan) and 64–67% call it very important (2017 survey).
- **Tool:** `GET /license` returns the SPDX id; compare it against the SPDX `isOsiApproved` flag; offer verbatim license texts.
- **Det. vs model:** fully deterministic. A model never writes or "recommends" license text.
- **Risk:** very little. Avoid anything that reads as legal advice.

### 5. Curated good first issues (no money on them)
- **Evidence:** about half of GFIs are never solved by newcomers. Good ones are clear, scoped and supported (Tan 2020/2023). The newcomer GFI merge rate fell from 61.9% to 42.2% between 2021 and 2025 (preprint). Bug GFIs merge best.
- **Tool:**
  - Score existing GFIs for context, files involved, acceptance criteria, test steps and a named reviewer.
  - Draft 3–5 candidates for the maintainer to edit and post.
  - Claim-then-work tracking with a stale-claim alert after about 14 days.
- **Det. vs model:** JEV flags. The maintainer applies labels and posts.
- **Risk:** the GFI label attracts agent PRs in 2026. Pair it with lever 6.

### 6. An intake built for the AI era: an AI policy, enforced templates, CI as a gate, and graduated limits
- **Evidence:** all of these are verified 2026 primary sources:
  - GitHub's PR caps and collaborator-only settings.
  - curl's end of bounty.
  - Hacktoberfest dropping PR counts.
  - LLVM and Ghostty policies.
  - GitHub's own warning that blanket restrictions hurt good-faith first-timers.
- **Tool:**
  - An AI_POLICY section template (disclose AI use, a human verified the work, GFIs are for learners).
  - A PR template with a test plan.
  - A check that CI is required on the default branch.
  - A recommendation for PR caps with an exemption after one merged PR.
  - Triage *recommendations* that reuse Linus's existing slop detection and sandbox verification.
- **Det. vs model:** heuristics plus sandbox decide. The model flags.
- **Risk:** locking out real newcomers too early. Recommend limits only when spam is observed.

### 7. Honest community and security files that are true, not merely present
- **Evidence:**
  - Issue templates go with much faster resolution (Sülün; large projects).
  - A code of conduct has one DiD study behind it (Sun 2026, partly verified).
  - Scorecard, Best Practices and OSPS Baseline L1 are the accepted rubrics.
  - `health_percentage` can reach 100% with empty files.
- **Tool:**
  - Fill missing files from verbatim canonical texts (Contributor Covenant 3.0, SECURITY.md) with real repo facts: contact address, test command from pyproject or CI.
  - Deliver them as a branch plus a PR.
  - Check that private vulnerability reporting is enabled.
  - Read the public Scorecard result and explain the checks that are expected to score low before about 90 days (Maintained, Contributors).
- **Det. vs model:** the model only fills blanks and flags gaps.
- **Risk:** "community-health theatre". Verify that the code-of-conduct contact exists and that CONTRIBUTING commands run (lever 1).

### 8. Releases and visible activity
- **Evidence:** recent commits are a newcomer signal (Qiu). A release gives about 1.49× weekly stars (Borges & Valente). awesome-python and Console.dev require stable or recent activity. Trusted Publishing produces attestations.
- **Tool:** SemVer tag check, `generate-notes`, CHANGELOG scaffold, a "last release N days ago" nudge, and checks for trusted publishing and PyPI metadata.
- **Det. vs model:** deterministic. A model may summarise notes for human edit.
- **Risk:** fake activity. Never generate commits.

### 9. Recognition of every contributor
- **Evidence:** commit counts miss most per-project contributors (All Contributors study). Being thanked and answered drives retention (lever 2).
- **Tool:** credits in release notes and a contributors file generated from the ledger, including docs, triage and design, with the contributor's consent to be named.
- **Det. vs model:** deterministic from the ledger.
- **Risk:** naming people who did not consent.

### 10. Launch readiness gates and channel rules, never auto-posting
- **Evidence:**
  - A successful HN post brings a real but short spike (74 to 138 median stars in 3 days, IEEE Computer).
  - Most launches get nothing.
  - Posts by fans beat self-promotion.
  - Attention gives about +7% stars but only about +2% contributors.
  - The channel rules themselves are primary sources.
- **Tool:**
  - A "ready to show" gate made of levers 1, 3, 4 and 8.
  - Eligibility dates: awesome lists need 30 or more days; Console.dev takes pre-1.0 only; Lobsters is for members only.
  - Draft linting that flags superlatives and missing "how to try" links.
- **Det. vs model:** the gates are deterministic. The model drafts for the human to post.
- **Risk:** sliding into growth hacking. Launch is a small part of the evidence, so keep it small in the product.

### 11. Honest metrics: returning contributors over stars
- **Evidence:** stars correlate weakly with downloads (0.14–0.47). Downloads are inflated by mirrors and CI. Fake stars are common. GitHub keeps traffic data for only 14 days.
- **Tool:**
  - Daily snapshots of traffic and referrers into the local store.
  - A weekly report whose headline is first-time contributors, returning contributors and response time.
  - Stars shown but never as the headline.
  - A burst detector on the maintainer's own repo.
- **Det. vs model:** deterministic.
- **Risk:** needs admin read; the burst heuristic may produce false positives, so flag rather than accuse.

### 12. Owner and funding readiness: decide early, apply late
- **Evidence (program rules, verified):**
  - FLOSS/fund excludes very new projects.
  - Sovereign Tech Fund excludes prototypes.
  - Open Source Collective requires an org-owned repo.
  - The Secure Open Source Fund wants traction and governance.
  - MOSS is on hiatus. Peer Bonus has ended.
  - Only about 2 in 5 developers who seek sponsorship receive any.
- **Tool:**
  - A day-0 warning: "personal-account repo blocks Open Collective later".
  - A dated `programs.yml` with `last_verified`, returning "unknown" when stale.
  - Gap computation in code.
  - A reproducible evidence packet (dependents, downloads, outside contributors, response times) for the human to paste into applications.
- **Det. vs model:** deterministic.
- **Risk:** stale program data, and implied funding promises. Never estimate payouts.

---

## 3. Do-not-build list

| Don't build | Why |
|---|---|
| Star, follow, upvote or "engagement exchange" features of any kind | Breaks GitHub's Acceptable Use Policy and HN rules. Fake stars help for less than two months and then become a liability (verified). |
| Auto-posting to HN, Reddit, X, Bluesky, newsletters; auto-PRs to awesome lists | Breaks channel rules; fan posts outperform self-promotion; violates Linus's "nothing outward-facing without the maintainer's flag". |
| Scraping or messaging other repos' stargazers or contributors; cold DMs | This is the exact misuse GitHub cites for restricting those endpoints; it is spam. |
| Auto-replies, auto-labels or comments posted as the maintainer | Retention depends on *human* interaction; LLVM forbids it; erodes trust. |
| Money on good first issues, per-PR payouts, PR-count leaderboards | Hacktoberfest dropped PR counts and curl ended its bounty; tea.xyz-style volume rewards produced six-figure spam campaigns; race bounties attract agent swarms. |
| An "AI writes your first contribution" feature for newcomers | It turns learning tasks into slop and is banned by major projects. |
| Model-written licenses, codes of conduct, legal or "which license" advice | Legal texts must be verbatim; legal advice is out of scope. |
| A composite "health" or "popularity" score as the goal | `health_percentage` can be faked with empty files; it becomes a vanity metric. Call Scorecard and Best Practices rather than reimplementing them. |
| Model-written READMEs, grant proposals or statistics that nobody verified | NLnet rules mostly-LLM work ineligible; overclaiming destroys first impressions; launch stats are often fabricated. |
| Generated commits, fake issues, alt-account contributors to look active | Dishonest, and detectable. |
| Custody of funds, or a dependency on third-party bounty escrow | Bountysource took contributors' money down with it. |
| Building on Repolinter (archived), Augur (left CHAOSS) or OSS Insight (closing 2026-12-04) | All three are dead or dying. |
| Promises of Trending, virality, awards or funding | Only 2.3% of top repos grew virally; most launches flop; programs mostly reward existing adoption. |

---

## 4. Where Linus already has an edge

1. **Docker sandbox plus receipts makes "docs are true" possible.** Lever 1 is the highest-ranked, and per R4's landscape no tool does it: Scorecard, Allstar and the community profile only check that things exist. Linus already runs untrusted code reproducibly and emits re-runnable receipts. A "quickstart verified on <date>, receipt <hash>" result is a trust signal that is expensive to fake, which is exactly the kind of signal the research says newcomers respect.
2. **Verified bounties are the honest bridge from "getting started" to "getting rewarded".** The evidence says naive bounties attract slop. Linus already rejects slop and attacks, verifies with tests and generated oracles, and splits a fixed pool under hard invariants. The cold-start rule set (no money on GFIs, a merged unpaid PR before paid work, claim-first, one active claim, pay early on fresh issues, maintainer holds the money) is a policy layer on top of an engine Linus already has.
3. **JEV yes/no judgements fit the questions that matter.** Every model question the researchers proposed is a cheap typed yes/no with a probability, used to flag, never to decide:
   - Is this GFI scoped?
   - Does paragraph 1 say who it's for?
   - Is this CONTRIBUTING boilerplate?
   - Does the README claim absent features?
   - Is this reply hostile?
   
   This is "models route and flag" applied directly.
4. **The humans-approve ledger becomes a recognition and evidence engine.** The ledger already records who did what, verified how. That is the raw material for contributor credits (lever 9), returning-contributor metrics (levers 2 and 11) and the dated funding evidence packet (lever 12), and it has provenance no analytics dashboard has.
5. **Linus already has `init`, `doctor`, `status`, labels and a GitHub client.** Most of levers 3, 4, 7 and 8 are additional checks on the existing surfaces (`init` for a fresh repo, `doctor` for readiness, `status` for responsiveness). This is an extension of the current CLI, not a new product.
6. **The anti-slop posture is the 2026 differentiator.** The defining 2026 problem for small maintainers is AI-generated PR floods (all verified). Linus's existing rejection pipeline plus the intake recommendations in lever 6 address what new maintainers will actually face once a GFI label or a launch brings attention.

---

## 5. Open questions for the product team

1. **Scope of the first release.** Proposed core: levers 1–4 and 6 (verify, respond, first screen, license, intake), as `linus init --fresh` plus `linus doctor --launch`, with `status` showing responsiveness. Are launch kit, pulse and funding deferred?
2. **Write path.** Are all file fixes delivered as a branch plus PR, which matches the philosophy? Which GitHub settings (private vulnerability reporting, topics, description, PR caps) may Linus change, and does each need its own explicit flag?
3. **Running other people's READMEs.** What is the sandbox policy for quickstarts that need network access, secrets, GPUs or long installs? What are the timeout and cost caps? Is "not verifiable" a first-class outcome?
4. **Bounty rules for new repos.** Do we hard-code "no money on GFIs" and "merged unpaid PR before paid work" as invariants, or make them defaults the maintainer can change?
5. **Response promise.** Does Linus ask the maintainer to declare a promise (for example 72h) and alert against it, or use a fixed default? Given weak evidence on exact thresholds, a declared promise looks more honest.
6. **CONTRIBUTING timing.** Do we accept the resolution (a short, verified, repo-specific file on day 0; the full guide after the first outside PR), or follow R1's stricter "wait" reading?
7. **Program registry upkeep.** Who re-verifies `programs.yml`, and how often? Do we ship it at all if we cannot commit to a 90-day refresh? Should a stale entry block output or only warn?
8. **Metrics storage and permissions.** Daily traffic snapshots need admin read and a scheduler (cron or GitHub Action). Is that acceptable for a CLI that is otherwise run on demand?
9. **Model budget.** JEV for flags is cheap. Do we use gpt-5.4-mini for any drafting (GFIs, release notes, launch posts)? If so, what lint gate stops overclaiming before the maintainer even sees a draft?
10. **Positioning.** Is the promise "an honest first 90 days with verified proof", or does marketing want "popularity"? The evidence only supports the former, and the do-not-build list depends on holding that line.
11. **Org vs personal account at init.** Should `init` actively recommend creating the repo under an organisation? This helps Open Collective later but adds friction on day 0 for a beginner.
