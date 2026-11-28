# Researcher 1: Repo foundations and first impressions

Scope note: these sources were read directly (paper text or abstract, GitHub docs, live API responses) on 2026-11-29. Almost all the evidence below is observational, meaning correlation rather than proven cause. Where something could not be confirmed, the report says so.

## 1. Key findings

1. **The signals newcomers respond to are mostly the ones that are expensive to fake.** Qiu et al. (CSCW 2019) did 15 interviews and then modelled 9,977 GitHub projects.
   - Signals linked to attracting new contributors: stars (odds rise about 1.23x for each e-fold increase in stars), recent commits, more detailed READMEs (more headers) and issue/PR templates.
   - Signals with small negative links on average: having a website URL, having CONTRIBUTING, using labels, and impolite language.
   - CONTRIBUTING is linked with *fewer* new contributors in low-activity projects and with more in active ones. A website URL is negative only in low-activity projects.
   - For people making their very first GitHub contribution, code-quality badges were negative in less active projects.
   - Fast responses were not significant in the models, although interviewees said speed mattered.
   - Strength: strong (peer-reviewed, mixed methods, observational). https://doi.org/10.1145/3359224

2. **How a README is built is linked to stars.**
   - Liu, Noei & Lyons (IST 2022, 14,901 Java repos): most READMEs don't follow GitHub's guidelines, but those that do get more stars. Project name, usage, install steps, license info, code snippets and image links are all linked to more stars. The most common README structures belong to *less* popular repos. https://doi.org/10.1016/j.infsof.2022.106924
   - Wang, Wang & Chen (JSS 2023, 5,000 repos): after controlling for topics and license, the number of lists and how often the README is updated best separate popular from unpopular repos. https://doi.org/10.1016/j.jss.2023.111806
   - Fan et al. (EMSE 2021, 1,149 academic AI repos): the top three separating features are links to other GitHub repos in the README, the number of images in the README, and having a license. https://arxiv.org/abs/2010.02472
   - Strength: strong but correlational. Popular projects may simply update their READMEs more.
   - Gap: I found no measured study of what visitors do in their first minute, or of demo GIFs specifically. The case for visuals rests on these image-count correlations.

3. **Bad documentation is the most common complaint, and the license is the document people care about most.** GitHub's Open Source Survey 2017 (5,500 randomly sampled respondents):
   - 93% had run into incomplete or outdated docs, and 60% of contributors rarely or never write docs.
   - 64% say a license is very important when deciding to *use* a project; 67% say so when deciding to *contribute*.
   - 50% had witnessed a negative interaction and 18% had experienced one; 21% of those affected stopped contributing.
   - Nearly a quarter of respondents read and write English less than "very well".
   - Strength: medium (large survey, but from 2017). https://opensourcesurvey.org/2017/

4. **Most repos skip the basics, so doing them well stands out.** Octoverse 2025:
   - About 63% of public repos have a README, 5.5% have a contributor guide and about 2% have a code of conduct.
   - March 2025 had a record 255,000 first-time contributors in one month.
   - Strength: medium (platform data, descriptive only). https://github.blog/news-insights/octoverse/octoverse-a-new-developer-joins-github-every-second-as-ai-leads-typescript-to-1/

5. **License: having one matters a lot; which one matters little, as far as the evidence shows.**
   - With no license the code is under exclusive copyright, and people can't legally reuse it. https://choosealicense.com/no-permission/
   - License presence is one of Fan et al.'s top three popularity features.
   - I found no rigorous recent GitHub study showing that a permissive or copyleft license changes stars. A 2025 literature review describes the evidence as a trade-off (copyleft may limit user interest but attracts intrinsically motivated contributors). https://arxiv.org/abs/2507.05270
   - Strength: presence is medium; the effect of license type is weak.

6. **Badges work when they measure something, and too many hurt.** Trockman et al. (ICSE 2018, 294,941 npm packages; 46% use badges):
   - Badges that test something real (build status, coverage, dependency freshness) go with more tests, better PRs and fresher dependencies.
   - Adding a first badge goes with about a 33% jump in downloads, but the boost fades over time.
   - In popular packages, more than about 5 badges goes with *fewer* downloads.
   - Strength: strong (regression discontinuity design, observational). https://doi.org/10.1145/3180155.3180209

7. **Issue templates help.** Sülün et al. (TOSEM 2024; 100 large projects, 1.9M issues):
   - Projects with templates resolved issues in about 103 days instead of about 381.
   - YAML issue forms also cut reopenings and discussion length.
   - Strength: medium (large projects only; maturity may confound it). https://doi.org/10.1145/3643673

8. **CONTRIBUTING should grow with the project, not be pasted in on day one.**
   - Gaughan et al. (CHASE 2025; 4,226 READMEs, 714 CONTRIBUTING files): projects write a minimal README early, but CONTRIBUTING usually appears *after* a wave of contributions, and first versions rarely focus on community. https://arxiv.org/abs/2502.18440
   - ContribAlign (arXiv, Oct 2026): contribution guides are often incomplete or outdated. LLM revisions grounded in the repo's actual practice scored highest in human evaluation, and the conflict checker reached 97.3% precision. https://arxiv.org/abs/2610.21316
   - Strength: medium.

9. **Codes of conduct now have causal-design evidence behind them.**
   - Sun et al. (ICSE 2026, difference-in-differences design): communities with a code of conduct attract more new contributors, and fewer existing contributors drift away over the long term. Earlier studies were mixed. https://conf.researchr.org/details/icse-2026/icse-2026-research-track/226/Beyond-Adoption-Examining-the-Evolution-and-Impact-of-Codes-of-Conduct-on-Open-Sourc
   - Contributor Covenant 3.0 was released in July 2025. https://ethicalsource.dev/blog/contributor-covenant-3
   - Strength: medium-strong (one rigorous study).

10. **"Good first issues" need care.** Tan, Zhou & Sun (FSE 2020; 9,368 good first issues in 816 projects):
    - They take longer to resolve than ordinary issues, and about half are never solved by newcomers.
    - Good ones have a clear description, limited scope and skill requirements, and support on offer.
    - Strength: strong. https://doi.org/10.1145/3368089.3409746

11. **Stars matter to people, and they get gamed.**
    - Borges & Valente (JSS 2018, survey of 791 developers): about 3 in 4 look at stars before using or contributing. https://arxiv.org/abs/1811.07643
    - He et al. (ICSE 2026): about 6.0M suspected fake stars and 18,617 repos with fake-star campaigns (2019–2024). Fake stars help for less than two months and become a liability after that. https://arxiv.org/abs/2412.13459
    - GitHub's Acceptable Use Policy bans "rank abuse, such as automated starring or following". https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies
    - Strength: strong.

12. **Attention is not the same as contributors.** Fang et al. (ICSE 2022, 44,544 tweets): a burst of tweets brings about 7% more stars but only about 2% more commit authors.
    - Strength: strong. https://cmustrudel.github.io/papers/fang2022twitter.pdf

13. **How you respond may matter as much as how fast.**
    - Steinmacher et al. (2013): newcomers' decision to leave was shaped by who answered and what kind of answer they got. A missing answer was not shown to be a factor. https://experts.nau.edu/en/publications/why-do-newcomers-abandon-open-source-software-projects/
    - CHAOSS's Starter Project Health model tracks four metrics: Time to First Response, Change Request Closure Ratio, Contributor Absence Factor (the smallest number of people who make 50% of contributions) and Release Frequency. Its source suggests a human response within two business days as a guideline. https://chaoss.community/kb/metrics-model-starter-project-health/
    - Strength: mixed.

14. **Security trust standards exist, and they are rubrics rather than proof of popularity.**
    - OpenSSF Scorecard runs about 19 checks scored 0–10, for example: Branch-Protection, CI-Tests, Code-Review, Dangerous-Workflow, Dependency-Update-Tool, License, Maintained, Pinned-Dependencies, SAST, SBOM, Security-Policy, Signed-Releases, Token-Permissions and Vulnerabilities. https://github.com/ossf/scorecard/blob/main/docs/checks.md
    - The Best Practices badge "passing" level has 67 self-certified criteria across six areas: basics, change control, reporting, quality, security and analysis. Examples: a FLOSS license, a documented contribution process, unique version numbers and release notes, an automated test suite, a vulnerability process with first response within 14 days, and static analysis. https://www.bestpractices.dev/en/criteria/0
    - OSPS Baseline Level 1 is described as the "universal security floor" for any project. https://baseline.openssf.org/
    - Strength: medium (standards and consensus, not outcome studies).

15. **The 2026 context: AI-generated pull requests flood projects.**
    - GitHub added settings on 2026-02-13 to disable PRs or limit them to collaborators. Per press reports, caps on open PRs and limits on issue creation followed later in 2026. https://github.blog/changelog/2026-02-13-new-repository-settings-for-configuring-pull-request-access/
    - GitHub's own guidance (Aug 2026): put AGENTS.md files next to the code they govern, enforce the PR template, and make CI a hard gate. https://github.blog/open-source/maintainers/your-contributors-are-ai-first-now-is-your-project/
    - Projects' AI policies aim to protect scarce maintainer attention and keep a path open for newcomers to learn (Robles & German, arXiv Sep 2026). https://arxiv.org/abs/2609.07919
    - Strength: medium.

## 2. What a brand-new maintainer should do (first 90 days)

**Before going public (day 0)**
1. Choose a clear name and check it for conflicts (https://opensource.guide/starting-a-project/).
2. Add a LICENSE from choosealicense.com. Decide before the first outside contribution, because relicensing later is hard.
3. Write the README. The first screen should have:
   - a one-line pitch: what it does and for whom;
   - one real screenshot, GIF or terminal recording of actual output;
   - install steps and a quickstart you can copy, paste and run on a clean machine;
   - a minimal usage example;
   - an honest status (for example alpha);
   - where to get help, a two-line "how to contribute", and the license.
   Use lists and headers. Keep to 4 badges or fewer, and only ones that measure something (CI, coverage, version).
4. Fill in repo metadata:
   - the description;
   - 5–10 accurate topics (rules: up to 20, lowercase, at most 50 characters each);
   - a custom social preview image (1280×640 recommended, under 1 MB);
   - a homepage only if it is actually maintained.
5. Set up the safety basics:
   - CI that runs tests on every PR;
   - branch protection or rulesets on the main branch;
   - Dependabot;
   - SECURITY.md, plus private vulnerability reporting turned on;
   - a check that no secrets are in the git history.
6. Add YAML issue forms (bug and feature) and a PR template with a test plan.
7. Add CODE_OF_CONDUCT (Contributor Covenant 3.0) with a real contact address.

**Weeks 1–2**
8. Tag v0.1.0 with human-readable release notes, start a CHANGELOG (Keep a Changelog format, SemVer), publish to the package registry, and consider immutable releases (generally available since 2025-10-28).
9. Write 3–5 real good first issues. Each should name the files involved, say what "done" means, and say who will help.
10. Optional: CITATION.cff for research software (it adds GitHub's "Cite this repository" button). Hold FUNDING.yml until there is something real to fund.

**Weeks 2–6**
11. Give every issue and PR a kind human reply within about 2 business days.
12. Keep commits and releases visibly regular, since recent activity is a measured signal.
13. Run Scorecard and fix the high-risk checks. Start the Best Practices "passing" questionnaire.

**Weeks 6–12**
14. Once outside contributors exist, write a full CONTRIBUTING based on what actually happens: setup, test commands, review norms, and an AI-contribution policy. Add AGENTS.md.
15. Track the four CHAOSS starter metrics monthly. Keep the README updated, since update frequency is linked to popularity.
16. Add Scorecard and Best Practices badges only once the scores are worth showing.

## 3. What a CLI can automate or check

| Check | How |
|---|---|
| Health files present | `GET /repos/{o}/{r}/community/profile`: gives `health_percentage` and `files.{code_of_conduct, code_of_conduct_file, license, contributing, readme, issue_template, pull_request_template}`, plus `description` and `documentation`. Doesn't work on forks. It checks that files *exist*, not that they are any good. |
| Security policy, funding, preview, topics, license | GraphQL `Repository` fields (I confirmed these with a live schema query): `isSecurityPolicyEnabled`, `securityPolicyUrl`, `fundingLinks`, `usesCustomOpenGraphImage`, `openGraphImageUrl`, `repositoryTopics`, `homepageUrl`, `licenseInfo`, `codeOfConduct`, `contributingGuidelines` |
| Fix metadata | `PATCH /repos/{o}/{r}` (description, homepage); `PUT /repos/{o}/{r}/topics` |
| Turn on security settings | `PUT/GET /repos/{o}/{r}/private-vulnerability-reporting`; `PUT .../vulnerability-alerts`; `PUT .../automated-security-fixes` |
| Social preview | No REST endpoint to set it. The tool can generate the 1280×640 image and the maintainer uploads it. |
| Default health files | Supported names: CODE_OF_CONDUCT, CONTRIBUTING, SECURITY, SUPPORT, FUNDING.yml, ISSUE_TEMPLATE, DISCUSSION_TEMPLATE, plus the newer ACCESSIBILITY.md and VULNERABILITY_REPORT.yml. They can be shared from a public `.github` repo. GOVERNANCE.md is not on the list, and licenses can't be inherited. |
| README lint (file checks) | H1 plus a one-liner near the top; install, usage and license sections; a fenced code block; an image or GIF; relative links resolve; 5 badges or fewer; under 500 KiB (GitHub truncates beyond that) |
| **Quickstart actually works** | Run the README's install and quickstart commands in a fresh Docker sandbox. This is the strongest signal because it can't be faked. |
| Model judgements (flag only) | Yes/no plus a probability: "Does the first paragraph say what it does and for whom?", "Does the README claim features the code lacks?", "Is this issue a good first issue (clear, small, supported)?", "Is this reply polite?" |
| Templates | License texts copied verbatim from the official SPDX/choosealicense texts; Contributor Covenant 3.0 verbatim with a contact slot; SECURITY.md; YAML issue forms; PR template; CITATION.cff from pyproject; CHANGELOG; release notes via `POST /repos/{o}/{r}/releases/generate-notes` |
| Scorecard / Best Practices | `https://api.securityscorecards.dev/projects/github.com/{o}/{r}` (only has repos in the weekly scan or ones that publish results; otherwise run the Scorecard action or CLI). `https://www.bestpractices.dev/en/projects.json?url=...`. I confirmed both respond. |
| CHAOSS metrics | From the issue, PR, commit and release APIs: time to first *human* response (excluding bots), closure ratio, contributor absence factor, release frequency |

## 4. Anti-patterns and traps

- **Buying stars, star-for-star swaps, automated starring or following.** These break GitHub's Acceptable Use Policy, help for less than two months, and then become a liability.
- **Badge walls and vanity badges.** More than about 5 badges goes with fewer downloads. "PRs welcome" badges with no responsiveness behind them are cheap signals, and visitors discount those.
- **Boilerplate CONTRIBUTING or code of conduct in a dead or brand-new repo.** This goes with fewer newcomers in low-activity projects. So does a guide that contradicts how the project actually works, or a code of conduct with no real contact.
- **Homepage links to placeholder or stale sites.** These are negative in low-activity projects.
- **Labelling vague or hard issues "good first issue".** About half go unsolved by newcomers, and in 2026 the label also attracts AI-generated junk PRs.
- **Event-chasing growth hacks.** Hacktoberfest 2020 brought spam floods and had to become opt-in. https://www.digitalocean.com/blog/hacktoberfest-recap2020
- **Promoting before the quickstart works.** Attention mostly turns into stars, not contributors, so a broken first impression wastes it.
- **Overclaiming.** Examples: benchmarks nobody can reproduce, "production-ready" on v0.1, AI-written READMEs that describe features the code doesn't have.
- **Unclear licensing.** No license at all, or a "non-commercial" or custom license presented as open source.
- **Chasing the health score.** `health_percentage` can hit 100% with empty files.
- **Tools that post, comment or label on the maintainer's behalf without approval.**

## 5. Implications for Linus

**Build:**
1. **A read-only launch audit.** Either `linus launch-check` or a `--launch` mode on `doctor`. It produces a ranked checklist (Must / Should / Later) where each item links to its evidence. It reuses the existing GitHub client plus the REST and GraphQL calls listed above.
2. **Verified quickstart.** Run the README's install and quickstart commands in Linus's existing Docker sandbox and report pass or fail. This is the "tests decide" philosophy applied to first impressions, and it is a real differentiator.
3. **Fixes delivered as a branch plus PR, never a push to the default branch.**
   - Legal and policy texts are copied verbatim from canonical sources and never written by a model.
   - The model only fills project-specific blanks and flags gaps.
   - Linus only writes files after the maintainer explicitly asks.
4. **A CONTRIBUTING file built from evidence when it is needed.** Derive it from pyproject, the Makefile, CI workflows and the actual test commands. Suggest it when the first outside PR arrives. Include an AI-contribution policy and AGENTS.md.
5. **Good-first-issue curation.** The JEV model scores candidate issues against the Tan et al. criteria, and the maintainer applies the label. A small bounty on a good first issue connects the "getting started" side to Linus's existing reward pipeline.
6. **CHAOSS metrics in `linus status`.** Show time to first response, closure ratio, contributor absence factor and release frequency, with nudges such as "3 issues waiting more than 2 business days".
7. **A release helper.** SemVer tags, generated notes, a CHANGELOG, and a recommendation to turn on immutable releases.
8. **Scorecard and Best Practices guidance.** Read the public scores and walk the maintainer through the passing criteria. Best Practices is self-certified, so only the maintainer can submit it.

**Do not build:**
- Anything that inflates stars or followers, or that auto-posts to HN, Reddit, X, DMs or other people's repos.
- Health-percentage or badge maximising treated as the goal.
- Model-written license or code-of-conduct text, or license "advice". Present choosealicense options and let the maintainer choose.
- Automatic labels, replies or comments without approval.
- A FUNDING or bounty pitch before the project works.
- README claims that no check backs up.
- Promises that a project will win awards. Whether a project qualifies for specific programs belongs to the funding research.
