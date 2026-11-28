# Researcher 3 of 4: Contributor cold start

Scope: how a new project gets its first contributors and keeps them, and where paid bounties help or hurt. Research date: 2026-11-29. Strength labels: **strong** = peer-reviewed or measured; **medium** = large practitioner data or a preprint; **weak** = anecdote or opinion.

## 1. Key findings

1. **Newcomers mostly get stuck on getting oriented and on how people treat them, not on the code.** Steinmacher et al.'s systematic review groups the barriers into five categories: social interaction, finding a way to start, documentation, code issues and the newcomer's own knowledge. Their later FLOSScoach model lists 58 barriers. In GitHub's 2017 survey (about 5,500 sampled respondents), 93% had run into incomplete or outdated docs. 18% had personally had a negative interaction, and 21% of those who saw or had one stopped contributing to that project. Octoverse 2025 still says contributor guides and codes of conduct are "still relatively rare." **Strong / medium.** https://doi.org/10.1016/j.infsof.2014.11.001 · https://opensourcesurvey.org/2017/ · https://github.blog/news-insights/octoverse/what-the-fastest-growing-tools-reveal-about-how-software-is-being-built/

2. **Whether a newcomer stays depends on how people interact with them, not on how the issue is written.** Zhou & Mockus (ICSE 2012) found that newcomers who had a reported issue fixed in their first month had roughly double the odds of becoming long-term contributors (the "roughly double" comes from the abstract as summarized; I did not read the full text). Hao et al. (2026 preprint) studied 45,865 first issues in 777 repos. Member comments and issue events were the strongest predictors of retention. Issue length and readability "contribute little." Maintainer comments had a mostly monotonic positive effect, and neutral tone retained best. About 47.6% made at least one further contribution; I computed that figure from their Table 1. **Strong / medium.** https://researchr.org/publication/ZhouM12-1 · https://arxiv.org/abs/2603.27136

3. **Fast responses matter, but the hard evidence is about avoiding long tails, not hitting a precise number of hours.**
   - Mozilla's mentoring wiki says contributors acknowledged within two days will generally return and those left two weeks will not. It cites no data. **Weak.** https://wiki.mozilla.org/Contribute/Coding/Mentoring
   - A practitioner analysis of six projects found 68% of contributors were one-timers. Leavers and stayers had similar median review waits, but at the 75th percentile leavers waited 117 hours against 34 for stayers. **Medium.** https://levelup.gitconnected.com/how-does-pr-review-wait-time-affect-your-open-source-project-d79bd0af0ea3
   - Steinmacher et al. (CHASE 2013) found that getting no answer was *not* shown to drive abandonment. The type of answer and who wrote it did. **Strong, small sample.** https://doi.org/10.1109/CHASE.2013.6614728
   - In 14,234 stalled PRs, only 39.56% of the contributors ever submitted another PR. **Medium.** https://arxiv.org/abs/2609.22625

4. **"Good first issue" labels help people find a way in, but only about a quarter of these issues go to newcomers, and that yield is falling.**
   - Tan et al. (2023) studied 48,402 closed GFIs in 947 repos. About 70% had an expert taking part, and half got an expert reply within a median of 8.5 hours of a newcomer's comment. Expert involvement was positively associated with a newcomer solving the issue. Even so, only about 26% of their auto-closed subset was solved by newcomers. **Strong.** https://arxiv.org/abs/2302.05058
   - Hoshikawa et al. (2026 preprint) studied 37 popular repos from 2021 to 2025. GFI labelling declined from January 2024. Newcomer engagement with GFIs held at about 27%. The merge rate of newcomer GFI PRs fell from 61.9% to 48.5% to 42.2%. PR size and description length had no association with merging; bug GFIs merged at 68.7% against 52.9% for docs. The authors suggest AI-generated submissions as one possible cause but did not measure it. **Medium.** https://arxiv.org/abs/2604.27532

5. **Mentoring has measured benefits, and rejected first attempts are common.** In Fagerholm et al.'s study (nine projects, 120+ students in Facebook Open Academy), mentored developers became active earlier than unmentored peers in the same projects. **Strong.** https://ieeexplore.ieee.org/document/6879055. Steinmacher et al. (ICSE 2018) counted 10,099 "quasi-contributors" in 21 projects whose 12,367 PRs were never accepted, and many reported feeling demotivated. **Strong.** https://www.ime.usp.br/~gerosa/papers/icse2018-Pinto.pdf. Public Lab wrote about 409 step-by-step "first-timers-only" issues and assigned issues to nearly 50 contributors in 20 days. **Weak to medium.** https://opensource.googleblog.com/2019/06/software-community-growth-through-first.html

6. **Recognising contributions is cheap, and counting commits misses most contributors.** In projects using the All Contributors model, simple commit counts capture most contributors across open source as a whole but miss most contributors within individual projects. **Medium.** https://arxiv.org/abs/2103.11007 · https://allcontributors.org/specification

7. **Bounties have narrow measured effects, and paying people can crowd out community work.**
   - Zhou et al. (TSE 2020) studied 5,445 Bountysource bounties ($406,425 total) on 3,509 issues. Bounties were linked to an issue getting addressed mainly when posted early and in projects that use bounties often. The bounty amount mattered most only in projects new to bounties. Funding long-standing issues risked wasting money. **Strong.** https://arxiv.org/abs/1904.02724
   - A Gitcoin study (4,000+ issues) found project length, issue description, bounty type and value correlated with outcomes. **Strong.** https://arxiv.org/abs/2309.15017
   - Conti et al. (NBER) found that receiving GitHub Sponsors money had "a long-lasting negative effect" on creating new repositories and a decline in community-oriented tasks. **Strong (working paper).** https://www.nber.org/papers/w31668

8. **Bounty platforms are fragile, and the market for bounties is now crowded with AI agents.**
   - Bountysource stopped paying out in 2023 and announced bankruptcy in November 2023. NewPipe reported losing about €6,400 in awarded bounties. https://en.wikipedia.org/wiki/Bountysource · https://newpipe.net/blog/pinned/announcement/we-have-lost-access-to-bountysource/
   - Gitcoin moved its bounties off the main site to Buidlbox and wound down Grants Stack in May 2025. https://support.gitcoin.co/gitcoin-knowledge-base/misc/cgrants-bounties-and-hackathons-sunsetting-faq
   - IssueHunt's homepage now presents a Japanese security bug-bounty platform, and Algora's homepage (as cached 2026-11-28) now sells a recruiting service. I could not confirm whether either one's open-source issue-bounty product is still active.
   - Blog audits in 2026 report Algora bounties drawing 8 PRs within 36 hours, and one $170 bounty drawing 158 "/attempt" comments. **Weak.** https://marchantdev.github.io/blog/bot-farms.html

9. **AI-generated contributions changed what each submission costs a maintainer in 2025–2026. This is the dominant fact today.**
   - **curl:** confirmed vulnerabilities fell from "north of 15%" of reports to "below 5%" in 2025. Over the bounty's life there were 87 confirmed vulnerabilities and more than $100k paid. The bounty ended on 31 January 2026 to "remove the incentives." **Medium (primary).** https://daniel.haxx.se/blog/2026/01/26/the-end-of-the-curl-bug-bounty/
   - **GitHub:** merged PRs grew from about 25M a month (January 2023) to more than 90M.
     - February 2026: a setting to disable PRs or restrict them to collaborators.
     - June 2026: a cap on how many open PRs a user without write access can have, and PRs opened by AI agents count toward it.
     - August 2026: the cap can be set at org level.
     - October 2026: exemptions by account age or by number of merged PRs.
     
     GitHub itself notes that restrictions can disproportionately hurt good-faith first-timers. https://github.blog/changelog/2026-06-17-limit-open-pull-requests-for-users-without-write-access/ · https://github.blog/changelog/2026-10-28-pull-request-limits-exempt-contributors-by-age-or-history · https://github.blog/open-source/maintainers/how-pull-request-limits-are-cutting-down-the-noise/
   - **Hacktoberfest:** 2025 required 6 accepted PRs, up from 4, with 56,768 registrants and 23,592 opted-in repos. In 2026 "we're not counting PRs," because maintainers burned out on low-effort PRs and AI made them trivial to generate. https://www.digitalocean.com/blog/hacktoberfest-2025-wrapup · https://blog.mlh.com/mlh/hacktoberfest-2026-ai-belongs-to-everyone-3jl8
   - **How projects protect themselves:**
     - LLVM requires a human in the loop and disclosure of AI tool use, defines "extractive contributions," and states "using AI tools to fix issues labelled as 'good first issues' is forbidden." https://llvm.org/docs/AIToolPolicy.html
     - Ghostty uses an AI policy plus Vouch, a trust list of vouched-for contributors. https://simonwillison.net/2026/Feb/7/vouch/
     - tldraw auto-closes external PRs (January 2026). https://tldraw.dev/blog/stay-away-from-my-trash
     - Ladybird accepts code from maintainers only (5 June 2026). https://ladybird.org/posts/changing-how-we-develop-ladybird/

10. **Directories and mentoring programs rarely fit a brand-new solo project.**
    - goodfirstissue.dev requires at least 3 open beginner-labelled issues, at least 10 contributors, a README with setup steps, a CONTRIBUTING.md, recent activity and an open-source license. https://github.com/deepsourcelabs/good-first-issue
    - up-for-grabs.net lists labelled tasks of "a few nights" of work. https://up-for-grabs.net/
    - CodeTriage still emails issues to subscribers, but I found no dated 2025 confirmation that it is active. https://www.codetriage.com/what
    - Outreachy shrank its December 2025 cohort from about 65 to 25 interns, now requires at least $8,000 per intern from the community, and could not fund the May 2026 round from its reserves. https://www.outreachy.org/blog/2026-02-06/may-2026-call-for-mentoring-organizations/
    - GSoC 2026 leaves AI rules to each organization, and some ban AI even in proposals. https://developers.google.com/open-source/gsoc/resources/ai_guidance
    - LFX Mentorship is for LF-hosted projects and revised its stipends in June 2026. https://www.linuxfoundation.org/blog/strengthening-lfx-mentoring-a-fairer-stipend-model-and-a-shared-standard-of-excellence
    
    **Program pages (primary).**

## 2. What a brand-new maintainer should do, in order (first 90 days)

**Days 0–14: make the project easy to join.**
1. Add a license, and a README that covers the problem, a working quickstart, the current status and the non-goals.
2. Add a CONTRIBUTING.md that covers local setup, how to run the tests, "where to start," the review timeline you commit to, and a short AI policy: disclose AI use, a human must have read and run everything, and GFIs are for learning.
3. Add a CODE_OF_CONDUCT, a SECURITY.md, and issue and PR templates.
4. Make the tests runnable with one command. CI must pass on the main branch.
5. Create the labels `good first issue`, `help wanted`, `needs-triage` and `question`. Enable Discussions or add one chat link.
6. Set a review promise you can actually keep, for example a first human reply within 72 hours and a decision within 7 days. Publish it in CONTRIBUTING.

**Days 15–45: offer good starting tasks and answer quickly.**
1. Write 3–5 real good first issues: context, the exact files involved, acceptance criteria, how to test, and a named person who will review. Prefer real bugs, which merged best in the 2026 study. Do not make them artificially trivial.
2. Use claim-then-work: assign the issue to one person, and unassign after about 14 days without activity. This avoids several people racing on the same issue.
3. Personally answer every newcomer within your promised window, in a neutral and specific tone. Reviewing is mentoring: ask for one change at a time.
4. Thank and credit every contributor, including for docs, triage, bug reports and design. Name them in the release notes.

**Days 46–90: turn first-timers into regulars.**
1. After someone's first merge, offer them a slightly harder follow-up issue directly.
2. Track a few numbers: time to first human response, how quickly newcomer PRs are resolved, and how many first-timers come back for a second contribution.
3. Once you have about 10 contributors and open GFIs, apply to goodfirstissue.dev and up-for-grabs.
4. Turn on GitHub's open-PR cap only if spam actually appears. Exempt anyone with at least one merged PR.
5. Add money only after this foundation exists, and only for known contributors (see section 5).

## 3. What a CLI tool can automate or check

| Check or action | How |
|---|---|
| Community files present | `GET /repos/{o}/{r}/community/profile` (returns README, CONTRIBUTING, CODE_OF_CONDUCT, LICENSE, issue/PR templates and `health_percentage`; does not work on forks). Plus file checks for SECURITY.md and an AI policy section. |
| CONTRIBUTING quality | Model judgement (yes/no questions: does it have setup steps, a test command, a review promise, an AI policy?) plus actually running the documented test command in the sandbox. |
| "Fresh clone works" | Run the README quickstart and the test command in Docker. This directly addresses the "finding a way to start" barrier. |
| Labels | `GET/POST /repos/{o}/{r}/labels`; create the standard set. |
| GFI supply and quality | `GET /repos/{o}/{r}/issues?labels=good first issue&state=open`; model checks each issue for context, files, acceptance criteria and test steps; flags issues that are stale or assigned with no activity. |
| GFI drafting | Model drafts candidate GFIs from the code and existing issues using a template. The maintainer edits and publishes them; nothing posts automatically. |
| Newcomer detection | The `author_association` field on issues and PRs (`FIRST_TIMER`, `FIRST_TIME_CONTRIBUTOR`, `NONE`, …). |
| Time to first response (CHAOSS) | Issue comments, `GET /repos/{o}/{r}/pulls/{n}/reviews`, and the timeline. Exclude `user.type == "Bot"` and the author's own replies. Report the median and the 90th percentile, and alert on any newcomer item left more than N hours. |
| Newcomer retention | From PR history: how many first-timers make a second contribution within 90 days, and the newcomer merge rate. |
| Recognition | Generate a contributors file and release-note credits from the ledger, including non-code contributions. GitHub's generated release notes (`POST /repos/{o}/{r}/releases/generate-notes`) include a "New Contributors" section. |
| Discovery | `PUT /repos/{o}/{r}/topics`; check goodfirstissue.dev eligibility (`GET /repos/{o}/{r}/contributors` count ≥10, plus the conditions above). |
| Anti-slop gate | Heuristics (no linked issue, template ignored, brand-new account, many simultaneous PRs) plus the existing sandbox and oracle verification. Output a triage *recommendation* only; the maintainer decides. |
| Temporary lockdown | `PUT /repos/{o}/{r}/interaction-limits` (existing_users, contributors_only or collaborators_only, with an expiry). I could not verify whether the 2026 open-PR cap and PR-access settings are exposed in the REST API; treat them as UI-only until confirmed. |

## 4. Anti-patterns and traps

- **Paying for PR counts or racing bounties.** Hacktoberfest's PR count produced years of spam, and it was dropped in 2026. Open race bounties now attract dozens of agent-written PRs. curl's money incentive coincided with its confirmed-report rate falling below 5%.
- **Putting money on good first issues.** This turns a learning task into a race for AI agents. LLVM now explicitly forbids AI on GFIs.
- **Mislabelled GFIs.** Labelling vague, hard or core-design work as "good first issue" leads to rejection and leaves the newcomer feeling demotivated.
- **Funding long-stale issues to "unstick" them.** This is the measured waste case in the Bountysource study.
- **Relying on a third-party platform to hold the money.** Bountysource took contributors' payouts down with it.
- **Treating stars, forks or PR volume as a sign of growth.** Agent PRs inflate PR volume. What matters is returning contributors.
- **Bots that post as the maintainer** or reply automatically without human review. LLVM forbids this. It also fails the finding that what retains newcomers is real human interaction.
- **Closing the door entirely too early.** GitHub notes that PR caps and collaborator-only settings hurt good-faith first-timers. Prefer exemptions for people with merged PRs over blanket lockouts.
- **Dishonest growth:** buying stars, posting fake issues to look active, or exaggerating that the project is "AI-maintained."
- **Paying everyone.** The Sponsors study suggests that payment can crowd out community and service work.

## 5. Implications for Linus

**Build:**
1. **A `linus init --fresh` or `linus ready` audit.** It checks community files, AI-policy and review-promise sections, a fresh-clone test run in the existing sandbox, the label set, GFI supply and goodfirstissue.dev eligibility. Output is a checklist. The tool writes files locally only; publishing requires the maintainer's explicit flag.
2. **A GFI drafter and linter.** A model drafts issues from a template (context, files, acceptance criteria, how to test, named reviewer). JEV-style yes/no checks score existing GFIs. The maintainer approves before anything is posted.
3. **A newcomer response watcher in `linus status`.** It reports time to first human response, the 90th percentile, overdue newcomer items, and newcomers who did or did not return for a second contribution. This is the single highest-leverage number.
4. **Recognition as a first-class output of the close.** A credits file and release-note credits from the ledger, covering non-code work, with the contributor's consent to be named.
5. **Bounty rules that resist AI slop, reusing what Linus already has.**
   - No money on GFIs.
   - Paid work only for contributors with at least one merged unpaid PR, or by explicit assignment (claim first, one active claim per person).
   - Pay early on fresh issues.
   - Verification by tests and the sandbox before any payout.
   - Keep the monthly pool split by verified contribution rather than per-issue races.
   - Hold the money with the maintainer, not with Linus.
6. **A policy pack.** Templates for an AI_POLICY section (disclosure, human-verified, GFIs reserved for learners) and recommended GitHub settings: a PR cap, with exemption once someone has a merged PR.

**Do not build:**
- Star or traffic growth hacks, automatic social posting, or outreach DMs.
- Anything that auto-generates issues or PRs on others' repos.
- PR-count leaderboards or per-PR payouts.
- An "AI writes your first contribution" feature for newcomers.
- Auto-replies that post as the maintainer.
- Any feature that has Linus custody funds.

**Caveats:** Several 2026 sources are preprints or vendor blogs. The precise response-time thresholds have weak evidence behind them. Bounty-platform statuses change fast and should be re-checked before Linus names any platform.
