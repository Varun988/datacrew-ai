#!/usr/bin/env python3
"""Read-only local readiness audit. Does not access or change Render."""
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent

def inspect(root=ROOT, environ=None):
    environ = os.environ if environ is None else environ
    checks = []
    def add(name, status, detail):
        checks.append({"check": name, "status": status, "detail": detail})
    def source(path):
        file = root / path
        return file.read_text() if file.is_file() else ""

    bridge = source('backend/app/agents/advanced_unified_bridge.py')
    add('advanced opt-in gate', 'pass' if 'DATACREW_ENABLE_ADVANCED_SQL' in bridge and 'advanced:' in bridge else 'block',
        'Bridge must require both environment flag and advanced: prefix.')
    workflow = source('backend/app/agents/advanced_sql_workflow.py')
    add('bounded Groq retry', 'pass' if 'retry_groq_planner' in workflow else 'block',
        'Advanced Groq planner should use bounded retries.')
    route = source('backend/app/api/unified_analysis.py')
    add('safe exception propagation', 'pass' if 'except (AdvancedSQLPlannerError, AdvancedSQLResultError)' in route else 'block',
        'Specialized exceptions must reach FastAPI handlers.')
    main = source('backend/app/main.py')
    add('registered error handlers', 'pass' if 'register_advanced_sql_errors(app)' in main else 'block',
        'FastAPI must register advanced error handlers.')
    add('HTTP failure injection tests', 'pass' if (root / 'backend/tests/test_advanced_api_failure_injection.py').is_file() else 'block',
        'Required to test HTTP 502/503/500 without live Groq calls.')
    flag = environ.get('DATACREW_ENABLE_ADVANCED_SQL', '').strip().lower()
    add('current shell flag', 'pass' if flag not in ('true', '1', 'yes') else 'review',
        'Local shell flag only; this does NOT verify Render environment variables.')
    try:
        status = subprocess.run(['git', 'status', '--porcelain'], cwd=root, text=True,
                                capture_output=True, timeout=10, check=True)
        dirty = bool(status.stdout.strip())
        add('git working tree', 'review' if dirty else 'pass',
            'Review and commit intended changes before deployment.' if dirty else 'Working tree clean.')
    except (OSError, subprocess.SubprocessError):
        add('git working tree', 'review', 'Could not inspect git status.')
    sql_source = source('backend/app/services/advanced_sql.py')
    tests_source = source('backend/tests/test_advanced_topn_semantics.py')
    integration_tests = source('backend/tests/test_advanced_validation_integration.py')
    evidence = (all(token in workflow for token in (
                    '# M16.2D.6: full ranked group verification',
                    'expected = expected[:spec.limit]',
                    '"Top-N selection, order, or metric differs"',
                    '# M16.2D.7.1: fail closed on ranking or row verification failure',
                    'validation.get("status") != "verified"'))
                and ', group_value ASC NULLS LAST' in sql_source
                and all(token in tests_source for token in (
                    'test_grouped_topn', 'test_wrong_topn_group_rejected',
                    'test_wrong_order_and_truncation_rejected',
                    'test_null_metric_and_numeric_group_ties'))
                and 'test_ranking_failure_fails_closed' in integration_tests)
    add('top-N selection semantics', 'review' if evidence else 'block',
        'Implementation and regression tests found; run pytest and review edge cases.'
        if evidence else 'Missing deterministic ranking, fail-closed guard, or regression tests.')
    add('frontend tests and build', 'review',
        'Run npm test and npm run build; this audit does not execute them.')
    add('Render environment and rollback', 'review',
        'Manually confirm feature flag OFF, secrets, logs, release revision and rollback plan in Render.')
    return {'deployment_decision': 'NO-GO' if any(c['status'] == 'block' for c in checks) else 'MANUAL-REVIEW',
            'checks': checks}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='Print machine-readable JSON')
    args = parser.parse_args()
    report = inspect()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print('Advanced SQL deployment:', report['deployment_decision'])
        for check in report['checks']:
            print(f"[{check['status'].upper()}] {check['check']}: {check['detail']}")
    # A no-go is an audit result, not a command execution failure.

if __name__ == '__main__':
    main()
