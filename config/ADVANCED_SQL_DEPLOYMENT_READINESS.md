# Milestone 16.2D.5: Advanced SQL deployment readiness

## Current decision: NO-GO for enabling advanced SQL on Render

The backend has passed 163 tests as reported by the developer, including
HTTP failure injection, and the local success-path API smoke test. This is
strong evidence of local behavior, **not** production approval.

### Required before any flag rollout

1. Resolve or explicitly restrict grouped top-N selection correctness. The
   independent verifier currently checks returned metric values, not whether
   the selected groups are the correct top-N under ties, nulls or no order.
2. `uv run pytest -q` and `cd frontend && npm test && npm run build`.
3. `uv run python scripts/datacrew_m162d5_readiness.py --json`.
4. Run local API smoke with flag ON, then test legacy requests with flag OFF.
5. Inspect `git status --short`, review diffs, commit and push only intended changes.
6. In Render, confirm `DATACREW_ENABLE_ADVANCED_SQL` is unset/false. Do not
   enable it during this checkpoint. Confirm GROQ_API_KEY exists as a secret,
   not in source, and verify existing health checks and request-id logs.
7. Document rollback: set feature flag false and restart/redeploy service;
   if code itself regresses, redeploy last known-good commit.
8. Review request limits, rate-limit exposure, error logs, and user-facing
   frontend messages. Do not treat an HTTP 503 as permission for unbounded retries.

The readiness script is read-only, local, and deliberately reports NO-GO until
the top-N correctness limitation is resolved. It cannot inspect Render settings.
