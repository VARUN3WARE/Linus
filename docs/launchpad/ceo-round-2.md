# CEO, round 2: what to build next (November 29, 2026, after the first build)

Inputs: the roadmap status, the 33-repo dogfood, three code reviews, a claims
audit, and a usability test run as a first-time maintainer.

## Decision: three things, in this order, and nothing broader

1. **Day 0: from zero issues to a first good first issue.** A brand-new repo has
   no issues, so "label 1 to 3 good first issues" has nothing to label. Without
   a model, the deterministic path is a link that opens a new issue already
   labelled `good first issue`, prefilled with "Done when" (a checklist), the
   detected test command and the reviewer. The maintainer still writes and
   posts it. `--draft` and `--pr` also add a `good_first_issue.md` issue
   template.
2. **The re-run loop.** A re-run should feel like progress. It prints "Since
   your last check: fixed … · new to do …". If the starter files were drafted
   but `main` still lacks them, the step becomes "push the N starter files you
   drafted", with the exact git commands. After `--pr`, it becomes "merge your
   starter-files pull request".
3. **Choosing among PRs that fix the same issue.** `triage` shows the facts side
   by side: what it found, CI status, whether the PR adds tests, size, age and
   whether it's a first PR. It names which to review first by a stated rule and
   gives a thank-you note for the others. Linus doesn't pick a winner.
   CONTRIBUTING's draft asks contributors to comment on an issue before they
   start.

## Not tonight

- Model-drafted or scored good first issues.
- A networked quickstart sandbox.
- `--launch`, Scorecard, a programs list and contributor credits.
- Creating issues, labels or comments through the API.
- Picking a "winning" PR, or any score.
- Raising call ceilings.

Auditing the young repos' false ✗ rate needs hand judgement. That's for the
morning.
