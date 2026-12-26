#!/usr/bin/env python3
"""Static preflight: no network access and no secret values printed."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1]
checks = {
    'Frontend package lock': root / 'frontend/package-lock.json',
    'Frontend Vite config': root / 'frontend/vite.config.ts',
    'Frontend API client': root / 'frontend/src/services/analyticsApi.ts',
    'Frontend CI workflow': root / '.github/workflows/frontend-quality.yml',
    'Production config guide': root / 'config/PRODUCTION_SETUP.md',
}
failed = False
for name, path in checks.items():
    exists = path.is_file()
    print(f'{"PASS" if exists else "FAIL"}: {name}')
    failed |= not exists
api = root / 'frontend/src/services/analyticsApi.ts'
if api.is_file():
    content = api.read_text()
    relative = "'/api/v1/agent-analysis/unified'" in content or '"/api/v1/agent-analysis/unified"' in content
    print(f'{"PASS" if relative else "REVIEW"}: Same-origin unified API path')
    failed |= not relative
# Inspect only tracked file paths, not file contents or actual secrets.
try:
    import subprocess
    result = subprocess.run(['git', 'ls-files'], cwd=root, text=True, capture_output=True, check=True)
    suspicious = [p for p in result.stdout.splitlines() if Path(p).name == '.env' or Path(p).name.startswith('.env.') and not Path(p).name.endswith('.example')]
    if suspicious:
        print('FAIL: Git tracks environment files:', ', '.join(suspicious))
        failed = True
    else:
        print('PASS: No tracked .env secret files detected by filename')
except Exception:
    print('REVIEW: Git tracking check unavailable')
print('Preflight result:', 'NEEDS REVIEW' if failed else 'STATIC CHECKS PASSED')
sys.exit(1 if failed else 0)
