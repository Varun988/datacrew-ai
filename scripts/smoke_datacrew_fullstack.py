#!/usr/bin/env python3
"""Safe DataCrew full-stack smoke tests. No Groq calls unless --live-analysis."""
import argparse
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path
from uuid import uuid4


def request(url, method="GET", data=None, headers=None, timeout=45):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def check(base, live=False, csv_path=None):
    failures=[]
    def expect(label, condition, detail=""):
        print(("PASS" if condition else "FAIL") + " " + label + (": " + detail if detail else ""))
        if not condition: failures.append(label)

    status, headers, body = request(base + "/")
    expect("React homepage", status == 200 and b"<html" in body.lower(), f"HTTP {status}")
    status, headers, body = request(base + "/api/v1/health")
    try: payload=json.loads(body)
    except (ValueError,UnicodeError): payload={}
    expect("API health", status == 200 and payload.get("status") == "healthy", f"HTTP {status}")
    rid = {k.lower(): v for k, v in headers.items()}.get("x-request-id")
    expect("Request correlation header", bool(rid) and len(rid) == 32)

    status, headers, body = request(base + "/api/v1/agent-analysis/unified", method="POST", data=b"invalid", headers={"Content-Type":"text/plain"})
    expect("Unsupported upload rejected", status == 415, f"HTTP {status}")

    if live:
        path=Path(csv_path) if csv_path else Path("sample_data/sales.csv")
        if not path.is_file():
            expect("Sample CSV available", False, str(path))
        else:
            boundary="----datacrew"+uuid4().hex
            content=path.read_bytes()
            data=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"question\"\r\n\r\nCalculate total revenue\r\n".encode()
                  +f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"sales.csv\"\r\nContent-Type: text/csv\r\n\r\n".encode()
                  +content+b"\r\n"+f"--{boundary}--\r\n".encode())
            status, headers, body=request(base+"/api/v1/agent-analysis/unified",method="POST",data=data,headers={"Content-Type":f"multipart/form-data; boundary={boundary}"},timeout=120)
            try: result=json.loads(body)
            except (ValueError,UnicodeError): result={}
            expect("Live analysis completed", status == 200 and result.get("status") == "completed", f"HTTP {status}")
            if status == 200:
                sql=result.get("sql") or {}
                rows=sql.get("rows") or []
                value=rows[0].get("result") if rows else None
                expect("Expected sample revenue", isinstance(value,(int,float)) and abs(value-145000)<0.01, f"actual={value}")
                expect("Independent validation", (result.get("validation") or {}).get("status")=="verified")
    print(f"\nResult: {('PASS' if not failures else 'FAIL')} ({len(failures)} failed)")
    return not failures


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--base-url",default="http://127.0.0.1:8001")
    parser.add_argument("--live-analysis",action="store_true",help="Spend one Groq analysis request")
    parser.add_argument("--csv",default="sample_data/sales.csv")
    args=parser.parse_args()
    base=args.base_url.rstrip("/")
    if not base.startswith(("http://","https://")):
        parser.error("--base-url must start with http:// or https://")
    try:
        success=check(base,args.live_analysis,args.csv)
    except Exception as exc:
        print(f"ERROR: Smoke test failed: {type(exc).__name__}: {exc}",file=sys.stderr)
        return 2
    return 0 if success else 1

if __name__=="__main__":
    sys.exit(main())
