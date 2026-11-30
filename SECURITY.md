# Security Policy

## Reporting a vulnerability

Please report security issues **privately**. Do not open a public GitHub issue
for a vulnerability in Linus.

**Preferred:** open a
[GitHub Security Advisory](https://github.com/VARUN3WARE/Linus/security/advisories/new)
on this repository. That keeps the report private until a fix is ready.

If advisories are unavailable to you, contact the maintainer
[@VARUN3WARE](https://github.com/VARUN3WARE) privately and say you have a
security report (do not paste exploit details in a public channel).

We will acknowledge reports as soon as we can, triage impact, and work on a
fix before any coordinated disclosure.

## Scope

### In scope

Security-relevant bugs in **this** project (Linus), including but not limited
to:

* **Sandbox escape** — ways untrusted PR or repo code can break out of the
  Docker sandbox, reach the host, or influence host-side decisions beyond the
  intended interface
* **Payment / ledger integrity** — forging receipts, bypassing invariants,
  double-paying, altering approved ledgers, or otherwise corrupting close /
  approve / payout accounting
* **Secret handling** — leakage or misuse of API keys, GitHub tokens, `.env`
  values, or other credentials through Linus code or its default workflows

Related trust-boundary issues in verification, receipt re-checking, or
host/sandbox result comparison are also in scope when they could lead to a
false pay, forged evidence, or credential exposure.

### Out of scope

* **Demo / sample repositories** used to showcase Linus (for example the
  public textkit bounty demo), and other third-party repos Linus merely
  audits — report issues in those projects to their own maintainers unless the
  root cause is a bug in Linus itself
* Social-engineering of maintainers, speculative issues without a concrete
  Linus impact, and feature requests (use normal issues/PRs for those)
* Vulnerabilities that only affect a misconfigured deployment outside Linus's
  documented defaults, unless Linus documentation or defaults encourage that
  misconfiguration

## Thanks

Responsible disclosure helps keep bounty closes honest. We appreciate reports
that include clear repro steps and impact, shared privately first.
