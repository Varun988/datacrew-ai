"""Create a local-only PostgreSQL password and connection URL."""
from pathlib import Path
import secrets
from urllib.parse import quote

path = Path('.env.checkpoint')
if path.exists():
    raise SystemExit('Existing .env.checkpoint preserved')
password = secrets.token_urlsafe(32)
url = 'postgresql://datacrew:' + quote(password, safe='') + '@127.0.0.1:5432/datacrew'
path.write_text('DATACREW_DB_PASSWORD=' + password + '\nDATABASE_URL=' + url + '\n')
path.chmod(0o600)
print('Created .env.checkpoint (local only). Never commit it.')
