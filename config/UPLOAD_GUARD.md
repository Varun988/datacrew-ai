# M15.5.2 Upload request protection

For `POST /api/v1/agent-analysis/unified`, this ASGI guard requires
`multipart/form-data` with a boundary and enforces a maximum **total HTTP body**
of 11 MiB by default. This allows approximately 1 MiB multipart overhead for
the frontend's 10 MiB file limit. Requests exceeding the limit return 413;
unsupported content types return 415. It checks both Content-Length and actual
streamed bytes, so chunked uploads cannot bypass the size cap.

Optional Render env variable: `DATACREW_MAX_UPLOAD_BODY_BYTES` (1024 through
52428800); default 11534336. Do not increase it casually on 512 MiB instances.

Tests from repo root:

```bash
uv run python -m unittest discover -s backend/tests -p test_upload_guard.py -v
uv run pytest -q
cd frontend && npm test && npm run build
```

Rebuild Dockerfile.fullstack and smoke-test health, homepage and a small CSV
analysis locally before deploying. The guard buffers up to the configured
request cap in memory. It does **not** inspect file extensions, file signatures,
CSV/Excel contents, decompression bombs, or enforce concurrency limits. Those
require endpoint-level validation and additional tests in a later checkpoint.
Rollback by reverting this commit and redeploying.
