# Researcher 2: How new open-source projects get discovered and launched

## 1. Key findings

1. **Most launches get almost no attention.** In 2025 a Show HN post had about an 11% chance of passing 10 points, the worst year on record, even though more posts were submitted than ever. For AI-topic posts, the chance of growing further after passing 10 points was lower than for other topics. In the older data, only about 10% of HN posts about 100 popular projects "succeeded."
   *Strength: medium.* This comes from a full scrape of Show HN plus a peer-reviewed sample.
   Sources: https://blog.sturdystatistics.com/posts/show_hn/ and https://arxiv.org/abs/1908.04219

2. **A post that does take off on HN brings a real but short-lived spike in stars.** Among popular projects, the median went from 74 stars in the 3 days before a successful HN post to 138 in the 3 days after. This was significant, with a medium effect size (Cliff's δ = −0.372).
   *Strength: strong* (IEEE Computer 2019).
   Source: https://arxiv.org/abs/1908.04219
   - A 2025 preprint looked at 138 AI-repo launches. The mean gain after HN was +121 stars at 24h, +189 at 48h and +289 at 7 days. The author says medians are "much lower" but does not report them.
   - HN score was the strongest predictor. The "Show HN" label gave no significant advantage (p = 0.39), and weekday versus weekend made no difference (p = 0.81). Posting at 12–17 UTC looked better, but that comparison was not adjusted for other factors.
   - *Strength: weak to medium* (single author, AI repos only, the paper's own tables contradict its text).
   Source: https://arxiv.org/abs/2511.04453
   - A third study of 1,814 AI repos found significant month-over-month increases after an HN post in stars (p = 0.001), forks (p = 0.004) and contributors (p = 0.021). There was no control group. Only 19% of the people posting were the project's own contributors.
   Source: https://arxiv.org/abs/2506.12643

3. **Star growth comes in bursts driven by promotion, and big growth is rare.** Among the top 5,000 repos, 58.2% grew slowly, 30.0% moderately, 9.3% fast and 2.3% virally.
   - Owners of fast-growing repos credited active promotion (64.7%). Owners of viral repos credited social media, mostly HN (72.7%).
   - Slow growth was blamed mainly on low activity (53.8%), not on a lack of promotion.
   - A release gives a small bump: a median of 1.49× the usual weekly stars.
   - Star counts correlate with forks (ρ = 0.558) and contributors (ρ = 0.502), but not with repo age.
   *Strength: strong* (JSS, survey plus mined data).
   Source: https://arxiv.org/abs/1811.07643

4. **Posts by other people work better than self-promotion, and attention mostly turns into stars, not contributors.** The study covered 44,544 tweets linking to 2,370 repos.
   - On average a tweet brought +7% stars and +2% contributors.
   - Tweets from fans were more effective than tweets from the developers themselves.
   - Specific requests for help got a better response than general promotion.
   - Extra attention also brought more feature requests without more people to handle them.
   *Strength: strong* (ICSE 2022 Distinguished Paper). The data predates the split of developers across X, Bluesky and Mastodon.
   Sources: https://cmustrudel.github.io/papers/fang2022twitter.pdf and https://www.eurekalert.org/news-releases/955920

5. **Developers do look at stars, but stars track real usage poorly.**
   - In a survey, 73% of developers said they consider stars before using or contributing to a project.
   - Across about 926k packages in PHP, Ruby and JavaScript, the correlation between stars and downloads was only 0.14 (JavaScript) to 0.47 (PHP).
   - Across 175k npm packages, the stars-to-downloads correlation was about 0.39.
   - PyPA warns that download counts are distorted by mirrors, caches, CI and deliberate inflation.
   - awesome-python decides admission mainly on PyPI downloads, "rather than GitHub stars."
   *Strength: strong.*
   Sources: https://arxiv.org/abs/1811.07643, https://www.ndss-symposium.org/ndss-paper/auto-draft-490/, https://arxiv.org/abs/1901.04217, https://packaging.python.org/guides/analyzing-pypi-package-downloads/ and https://github.com/vinta/awesome-python/blob/master/CONTRIBUTING.md

6. **Fake stars are common, give only a short boost, and become a liability.** StarScout (ICSE 2026) covered GitHub data from July 2019 to December 2024.
   - It found 6.0M suspected fake stars across 18,617 repositories.
   - At the peak, in July 2024, 16.66% of repos that received at least 50 stars that month had fake-star campaigns.
   - The abstract says fake stars "only have a promotion effect in the short term (i.e., less than two months)" and "become a liability in the long term."
   - 90.42% of the flagged repos had since been deleted. Only 0.42% of campaign repos ever reached Trending.
   - GitHub's Acceptable Use Policies ban rank abuse such as automated starring.
   - In a changelog post dated June 30, 2026, GitHub announced it would limit the stargazer and watcher listing endpoints to admins and collaborators, because those lists were being harvested for spam. The post gives no effective date and says only "soon."
   *Strength: strong.*
   Sources: https://arxiv.org/abs/2412.13459, https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies and https://github.blog/changelog/2026-06-30-upcoming-access-restrictions-to-public-api-endpoints-and-ui-views/

7. **How the README is written correlates with popularity.** All of these results are correlational.
   - In 1,149 academic AI repos, the strongest features separating popular from unpopular repos were links to other GitHub repos in the README, the number of images, and having a license (EMSE 2021).
   - In 14,901 Java repos, READMEs with GitHub's recommended sections got more stars, and most READMEs did not have them.
   - In 5,000 repos, updating the README often and using lists and links correlated with popularity (JSS 2023).
   - In GitHub's 2017 survey (about 5,500 respondents), 93% said incomplete or outdated documentation is a pervasive problem, and 64% said a license is very important when choosing a project.
   *Strength: medium* (correlational).
   Sources: https://arxiv.org/abs/2010.02472, https://enoei.github.io/papers/liu2022readme.pdf, https://petertsehsun.github.io/papers/jss_2023_readme.pdf and https://www.infoq.com/news/2017/06/github-survey-open-source

8. **Potential contributors look for signs of quality, community and popularity.** A study of 9,977 projects (CSCW 2019) found they look at the README, contributing guidelines, how quickly maintainers respond, friendliness, and recent commits.
   - In npm (294,941 packages), 46% of packages use badges. Badged packages tend to be more popular and have more PRs with tests.
   *Strength: medium to strong.*
   Sources: https://doi.org/10.1145/3359224 and https://cmustrudel.github.io/projects/badges

9. **Every launch channel has written entry rules.** *Strength: strong* (primary rule pages).
   - **Show HN:** people must be able to try the project, "ideally without barriers such as signups or emails." No landing pages. You must be available to discuss it. Asking friends to upvote or comment is "not ok."
   - **HN reposts:** a repost is allowed if the story had no significant attention in about the last year. Moderators also run a "second-chance pool" for overlooked stories.
   - **Lobsters:** invite-only. New users cannot submit self-promotion at all, and self-promotion must stay under a quarter of a user's stories and comments.
   - **Awesome lists:** the meta-list requires lists to be at least 30 days old. awesome-python requires the project to be at least a month old, production-ready (not alpha or beta), to have commits within 12 months, and bans coordinated multi-entry self-promotion.
   - **Console.dev:** lists only pre-1.0 or beta developer tools that are easy to install and well documented.
   - **Changelog News:** accepts your own work, but asks you to make the case that it is newsworthy.
   Sources: https://news.ycombinator.com/showhn.html, https://news.ycombinator.com/newsfaq.html, https://news.ycombinator.com/item?id=11662380, https://lobste.rs/about, https://github.com/sindresorhus/awesome/blob/main/pull_request_template.md, https://console.dev/selection-criteria, https://changelog.com/submit and https://pycoders.com/submit

10. **GitHub search mechanics reward a good description and good topics.** *Strength: strong* (GitHub docs), except Trending.
    - A default repository search matches only name, description and topics. The README is searched only with `in:readme`.
    - A repo can have at most 20 topics.
    - Contributors can filter for repos with `good-first-issues:>n` and `help-wanted-issues:>n`.
    - GitHub has never published how Trending works. *Weak:* everything said about it is guesswork.
    Sources: https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories, https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics and https://github.blog/news-insights/company-news/explore-what-is-trending-on-github/

11. **What did well recently.** Of 334 Show HN posts that passed 200 points between May 2025 and May 2026, 134 (about 40%) linked straight to github.com. The winners were mostly small, single-purpose personal projects with a story behind them. *Strength: medium to weak* (a scrape, not peer-reviewed).
    Source: https://dev.to/sab0tajue/i-scraped-every-show-hn-post-from-may-2025-to-may-2026-that-crossed-200-points-and-ran-a-5303
    - On Product Hunt in Q2 2026, Open Source had 243 launches (+143%) averaging 192 upvotes, against 190 for all launches. *Medium* (the platform's own data).
    Source: https://www.producthunt.com/p/general/product-hunt-s-state-of-tech-discovery-q2-2026
    - Bluesky's monthly active users fell about 52% from Q4 2024 to Q2 2026, according to Similarweb estimates reported by TechCrunch. I found no measured data on where developers now spend their time on social media. *Weak.*
    Source: https://techcrunch.com/2026/08/11/blueskys-active-user-base-is-shrinking-as-its-focus-expands-beyond-the-app/

12. **Documentation is where developers learn, and AI is increasingly the first stop.** In the 2025 Stack Overflow survey, technical documentation was the top learning resource (68%). The share who go to AI first was 36% for early-career developers and 39% for mid-career developers; this career-stage breakdown comes from a single Stack Overflow blog post. Proposals like llms.txt have no measured effect yet. *Strength: medium* for the survey, *weak* for any AI-discovery tactic.
    Sources: https://survey.stackoverflow.co/2025/ and https://stackoverflow.blog/2026/03/16/domain-expertise-still-wanted-the-latest-trends-in-ai/

13. **Novel projects get more stars but fewer contributors.** Across 38k Python projects, those built on unusual combinations of packages got more stars but had smaller contributor teams (ICSE 2024). *Strength: strong.*
    Source: https://conf.researchr.org/details/icse-2024/icse-2024-research-track/33/Novelty-Begets-Popularity-But-Curbs-Participation-A-Macroscopic-View-of-the-Python

14. **Secondhand "launch statistics" are often made up.** A news site credited figures to the Sturdy Statistics analysis that do not appear in that analysis: "37% got 50 signups," "8% got investor conversations." Any tool that gives launch advice must cite primary sources only.
    Source: https://news.lavx.hu/article/show-hn-2025-the-numbers-behind-hacker-news-launchpad

## 2. What a brand-new maintainer should do in the first 90 days

**Days 0–14: make it ready to try (before telling anyone)**
1. Write one sentence saying what problem the project solves and for whom. Use it as the GitHub description, and add 5–10 accurate topics (findings 10, 7).
2. Write a README that covers:
   - what it is and why it exists;
   - an install line that works in a clean environment;
   - a copy-paste example with its real output;
   - a GIF or screenshot;
   - an honest comparison with alternatives;
   - its status (alpha or beta);
   - license, contributing and links (findings 7, 8).
3. Add the community files: LICENSE, CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, and issue and PR templates.
4. Publish a tagged release with release notes. For Python, publish to PyPI with Trusted Publishing, which produces attestations by default (https://blog.pypi.org/posts/2024-11-14-pypi-now-supports-digital-attestations/).
5. Give people a way to try it with no signup: a terminal recording, a devcontainer or Codespace, or a hosted playground for web tools (finding 9).
6. Upload a 1280×640 social preview image (GitHub docs: https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview).
7. Open 3–5 `good first issue` and `help wanted` issues, each saying what "done" means.

**Days 15–30: soft launch**
1. Put it in front of 5–10 people who have the problem. Fix every point where they get stuck.
2. Write one technical post about how and why you built it.
3. Answer existing questions where the tool genuinely helps, and say that you made it.

**Days 30–45: public launch**
1. Post a Show HN on a weekday. Use a plain title ("Show HN: X – does Y"), add a first comment with the backstory, and stay around to answer questions. Never ask for votes.
2. Post once in the single most relevant subreddit, using its own format (for example, r/Python showcase posts commonly use "What My Project Does / Target Audience / Comparison"; I did not confirm whether that format is required).
3. Cross-post the blog post to dev.to.
4. Submit to newsletters: PyCoder's Weekly, Changelog News, and Console.dev while still pre-1.0.
5. Post on Lobsters only if you are already an established member.
6. If the launch flops, do not delete and resubmit. Improve the project and come back with a different angle, such as the blog post (finding 1).

**Days 45–90: turn attention into users and contributors**
1. Respond to every issue and PR within a couple of days (finding 8).
2. Ship small releases with notes. Each one is a small news hook (about 1.49×).
3. Once the project is at least 30 days old and stable, submit it to one or two topical awesome lists (finding 9).
4. Build integrations or examples with popular tools in your niche, and get listed in their docs or plugin lists. This is practitioner advice with no measured effect.
5. Ask satisfied users to write about it, because posts by fans beat self-promotion (finding 4).
6. Track stars, downloads excluding mirrors, referrers, first-time contributors and time to first response. Do not track stars alone (finding 5).

## 3. What a CLI tool can automate or check

| Check | How |
|---|---|
| Community files present | `GET /repos/{o}/{r}/community/profile` returns `health_percentage` and the missing files. Templates fill the gaps, written locally only. |
| Description, homepage, topics, license | `GET /repos/{o}/{r}` and `GET /repos/{o}/{r}/topics`, plus lint rules (≤20 topics, lowercase, hyphens). `PUT /topics` runs only behind an explicit flag. |
| README structure | File parse for the install, usage, example, license and contributing sections, image count, code blocks and dead links. A model judgement (a JEV yes/no) answers "does the first screen say what it is and who it is for?" |
| **README quickstart actually works** | Extract the install and example code blocks, run them in the existing Docker sandbox, and compare the output with what the README claims. This is "tests decide" applied to docs. |
| Release and registry hygiene | `GET /repos/{o}/{r}/releases` checks for release notes. `https://pypi.org/pypi/{name}/json` checks classifiers, `project_urls`, license and README rendering. The PyPI Integrity API checks for attestations. |
| Good-first-issue quality | List issues by label. Linus's existing "say what done means" rule plus a JEV check that each issue is specific and small. |
| Traffic and attribution | Snapshot `/traffic/views`, `/traffic/clones`, `/traffic/popular/referrers` and `/traffic/popular/paths` daily into the local store, because GitHub keeps only 14 days. Requires admin read. |
| Star history | `GET /repos/{o}/{r}/stargazers/history` (weekly series). Stargazers with `Accept: application/vnd.github.star+json` gives exact timestamps, available only to admins and collaborators once GitHub's announced restriction applies. |
| Suspicious star bursts | StarScout-style heuristics on the maintainer's own repo (new or empty accounts starring in bursts) to protect them and to keep those stars out of reported metrics. |
| Responsiveness | Time to first response on issues and PRs, a CHAOSS-style metric, from the issues and comments endpoints. |
| Channel eligibility | Rule checks dated from repo creation: try-able without signup (Show HN), ≥30 days old and stable (awesome lists), pre-1.0 (Console.dev). Lobsters only for established members, since new users cannot self-promote. |
| Launch drafts | Templates plus a model draft for the Show HN title and first comment, a subreddit post and a newsletter pitch. A linter flags unsupported superlatives and missing "how to try" links. Nothing gets posted. |
| Social preview | I could not verify an API that sets it or reliably detects a custom image, so this stays a manual checklist item. |

## 4. Anti-patterns and traps

- **Buying stars, star-for-star swaps, upvote rings.** They break GitHub's Acceptable Use Policies and HN's rules, the boost lasts less than two months before becoming a liability, and most flagged repos were deleted (finding 6).
- **Asking friends to upvote or post booster comments on HN.** HN penalizes or bans submissions and accounts for this.
- **Launching before people can try it.** A landing page or a signup wall is disallowed on Show HN and fails with readers.
- **Treating stars as success.** Stars correlate weakly with downloads, and downloads are inflated by CI and mirrors (finding 5).
- **Cross-posting the same link to many subreddits from a new account.** Moderators remove it, and Lobsters bars self-promotion from new users.
- **Deleting a post and resubmitting it** to game HN.
- **Awesome-list spam.** Multi-entry submissions, submissions before the project is 30 days old, or AI-generated entries get closed.
- **Attention without capacity.** A spike of feature requests with no responsiveness damages the signals contributors look for (findings 4, 8).
- **Decorative badges and unsupported claims** ("blazing fast" with no benchmark). Badges only help when they reflect real checks.
- **Chasing GitHub Trending.** The algorithm is unpublished, and fake-star campaigns rarely reached it anyway (0.42%).
- **Repeating secondhand "launch stats"** that trace back to nothing (finding 14).
- **Harvesting other repos' stargazers for outreach.** This is the misuse GitHub cited when it announced the restriction on those endpoints.

## 5. Implications for Linus

**Build (consistent with "models route and flag, tests decide, code does the math, humans approve"):**

1. **`linus ready OWNER/REPO`.** A deterministic readiness audit covering community profile, metadata, topics, license, release and PyPI metadata. It gives a score with each failing check explained, and writes missing files only as local drafts. JEV flags fuzzy problems such as README clarity, and code decides pass or fail.
2. **Verified quickstart (strongest fit for Linus).** Run the README's install and example in the existing sandbox, and issue a receipt that anyone can re-run without an LLM. "Proof, not promises" becomes a trust signal for new projects, and it carries over from bounty verification directly.
3. **Good-first-issue gate plus optional small bounties.** Reuse the rule that each issue says what "done" means. Combined with Linus's existing anti-slop verification, this is a credible way to turn newcomers' attention into merged contributions.
4. **`linus pulse`.** Daily snapshots of traffic, referrers, star history and downloads (excluding mirrors) into the store, with a weekly honest report: which channel brought visitors, installs, first-time contributors, and time to first response. Stars are shown, but never as the headline number.
5. **Launch kit.** Channel-rule checks with eligibility dates, draft posts linted against each channel's rules, and a 90-day calendar. Every piece of advice carries its source URL and evidence strength, the same way Linus decisions carry receipts.
6. **Inauthentic-activity guard.** Flag suspicious star bursts on the maintainer's own repo, and leave them out of reported metrics.

**Do not build:**

- Auto-posting to HN, Reddit, X or newsletters, or auto-PRs to awesome lists. These break the channels' rules and Linus's own rule that nothing outward-facing happens without the maintainer's explicit flag.
- Any star, upvote or "engagement exchange" feature, or paid promotion.
- Scraping or messaging other projects' stargazers.
- Model-generated statistics or "best time to post" claims beyond what the cited data supports. At most, say weekdays and being present to answer, with the evidence marked weak.
- Promises of Trending or "viral" outcomes. Only 2.3% of top repos ever grow virally (finding 3), and most launches get almost nothing (finding 1). Linus should set those expectations up front.

**Not verified:** how GitHub Trending works; whether an API can set or detect a custom social preview; whether r/Python's showcase format is mandatory; whether Reddit still publishes a platform-wide 9:1 self-promotion rule; where developers now spend their time on social media; and any measured effect of integrations, demos or llms.txt on adoption.
