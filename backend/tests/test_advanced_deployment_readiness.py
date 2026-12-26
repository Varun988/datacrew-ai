import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/datacrew_m162d5_readiness.py'
spec = importlib.util.spec_from_file_location('datacrew_readiness', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

def test_audit_never_approves_unresolved_top_n():
    report = module.inspect(root=ROOT, environ={})
    assert report['deployment_decision'] in ('NO-GO', 'MANUAL-REVIEW')
    assert any(c['check'] == 'top-N selection semantics' and c['status'] == 'review' for c in report['checks'])

def test_flag_enabled_requires_review():
    report = module.inspect(root=ROOT, environ={'DATACREW_ENABLE_ADVANCED_SQL': 'true'})
    assert next(c for c in report['checks'] if c['check'] == 'current shell flag')['status'] == 'review'

def test_report_has_no_secret_values():
    report = module.inspect(root=ROOT, environ={'GROQ_API_KEY': 'private-token-123'})
    assert 'private-token-123' not in str(report)
