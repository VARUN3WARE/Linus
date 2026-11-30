## Summary

<!-- What changed and why. Link issues if any. -->

## Audience / surface

- [ ] Core close path (gates, sandbox, allocate, ledger, receipts)
- [ ] GitHub integration (`--github`, `--comment`, labels, publish)
- [ ] Launchpad / cold-start helpers (`ready`, `pulse`, `triage`, `facts`)
- [ ] CLI / config / `bounty.yml` policy
- [ ] Evals / demo / docs / templates

## How to verify

<!-- Commands a reviewer can run. Prefer make targets or uv run linus … -->

```bash
# e.g.
uv run linus doctor
# make test / make judge / targeted pytest …
```

## Risk notes

- [ ] Does not weaken anti-gaming, sandbox isolation, or ledger hash checks
- [ ] Does not auto-move money or approve without a human `linus approve`
- [ ] GitHub writes stay behind explicit flags (`--comment`, `--pr`, publish)
- [ ] Secrets stay out of logs, fixtures, and committed files

## Checklist

- [ ] Tests or evals updated when behavior changes
- [ ] Docs / README touched if a user-facing command or rule changed
- [ ] Cold-start / paid-vs-unpaid rules still match `bounty.yml` intent (if touched)
