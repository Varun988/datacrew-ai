#!/usr/bin/env python3
"""HTTP health smoke test, using only the Python standard library."""
import sys
import urllib.request
import urllib.error

base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
if not base.startswith(('http://127.0.0.1:', 'http://localhost:', 'https://')):
    sys.exit('Use a local HTTP URL or an HTTPS URL.')
url = base + '/api/v1/health'
try:
    with urllib.request.urlopen(url, timeout=10) as response:
        payload = response.read(2048).decode('utf-8', errors='replace')
        print('Health HTTP status:', response.status)
        print('Response preview:', payload[:300])
        if response.status != 200:
            sys.exit(1)
except (urllib.error.URLError, TimeoutError) as error:
    sys.exit(f'Health check failed: {type(error).__name__}')
