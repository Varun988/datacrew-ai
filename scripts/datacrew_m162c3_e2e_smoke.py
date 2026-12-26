#!/usr/bin/env python3
"""M16.2C.3 local-only advanced SQL API smoke test (standard library)."""
import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid

CSV = b"region,revenue\nNorth,1000\nSouth,2000\nNorth,3000\nWest,1500\n"
QUESTION = "advanced: Show total revenue, average revenue, and transaction count by region, ranked by total revenue"

def multipart(fields, filename, content):
    boundary = "datacrew-" + uuid.uuid4().hex
    parts = []
    for key, value in fields.items():
        parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n").encode())
    parts.append((f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\nContent-Type: text/csv\r\n\r\n").encode() + content + b"\r\n")
    parts.append((f"--{boundary}--\r\n").encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"

def fail(message):
    print("FAIL:", message, file=sys.stderr)
    return 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="Local backend origin only")
    parser.add_argument("--timeout", type=float, default=45)
    args = parser.parse_args()
    parsed = urllib.parse.urlsplit(args.base_url)
    if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.username or parsed.password:
        return fail("Refusing non-local or HTTPS endpoint; run only against your local backend")
    if not 1 <= args.timeout <= 180:
        return fail("--timeout must be between 1 and 180 seconds")
    endpoint = args.base_url.rstrip("/") + "/api/v1/agent-analysis/unified"
    body, content_type = multipart({"question": QUESTION}, "m162c3_sales.csv", CSV)
    req = urllib.request.Request(endpoint, data=body, headers={"Content-Type": content_type, "Accept": "application/json"}, method="POST")
    print("Testing:", endpoint)
    print("Question:", QUESTION)
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as response:
            data = json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read(1500).decode("utf-8", errors="replace")
        return fail(f"HTTP {exc.code}: {detail}")
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        return fail(str(exc))
    if not isinstance(data, dict):
        return fail("Response must be a JSON object")
    sql = data.get("sql")
    if not isinstance(sql, dict):
        return fail("Missing sql object; advanced bridge may not be active")
    rows = sql.get("rows")
    if not isinstance(rows, list) or not rows:
        return fail(f"Missing advanced SQL rows: {sql!r}")
    if not all(isinstance(row, dict) for row in rows):
        return fail("SQL rows must be JSON objects")
    aliases = {key for row in rows for key in row if key not in {"group_value", "result"}}
    if len(aliases) < 3:
        return fail(f"Expected at least 3 metric columns; got {sorted(aliases)}. Check Groq plan and advanced bridge.")
    by_group = {str(row.get("group_value")): row for row in rows}
    if set(by_group) != {"North", "South", "West"}:
        return fail(f"Unexpected groups: {sorted(by_group)}")
    plan = data.get("plan")
    advanced_plan = plan.get("advanced_sql") if isinstance(plan, dict) else None
    if not isinstance(advanced_plan, dict):
        return fail("Missing plan.advanced_sql, which the React advanced table requires")
    metrics = advanced_plan.get("metrics")
    if not isinstance(metrics, list):
        return fail("Missing advanced plan metrics")
    operations = {}
    for metric in metrics:
        if isinstance(metric, dict) and isinstance(metric.get("alias"), str):
            operations[metric["alias"]] = metric.get("operation")
    expected = {"sum": {"North": 4000, "South": 2000, "West": 1500},
                "avg": {"North": 2000, "South": 2000, "West": 1500},
                "count": {"North": 2, "South": 1, "West": 1}}
    for op, group_values in expected.items():
        candidates = [alias for alias, operation in operations.items() if operation == op]
        if not candidates:
            return fail(f"Planner omitted {op} metric; plan: {advanced_plan}")
        alias = candidates[0]
        for group, wanted in group_values.items():
            actual = by_group[group].get(alias)
            if not isinstance(actual, (int, float)) or isinstance(actual, bool) or abs(actual - wanted) > 1e-6:
                return fail(f"{group}.{alias} expected {wanted}, got {actual!r}")
    validation = data.get("validation")
    if not isinstance(validation, dict) or str(validation.get("status", "")).lower() != "verified":
        return fail(f"Backend did not verify result: {validation!r}")
    trace = data.get("trace")
    if not isinstance(trace, list) or not all(name in trace for name in ("supervisor", "sql_analyst", "validator")):
        return fail(f"Incomplete agent trace: {trace!r}")
    print("PASS: 3 regions, sum/avg/count values, verified validation, and agent trace")
    print("Metric aliases:", ", ".join(sorted(aliases)))
    print("Plan:", json.dumps(advanced_plan, indent=2))
    print("Rows:", json.dumps(rows, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
