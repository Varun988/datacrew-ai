"""Deterministic scoring of structured plans for conversational analytics.

This evaluates plan fidelity, not the correctness of generated prose or security.
"""
from __future__ import annotations
from backend.app.services.memory_planning import memory_aware_question


def score_plan(plan: dict, expected: dict) -> dict:
    if not isinstance(plan, dict) or not isinstance(expected, dict):
        raise ValueError('plan and expected must be dictionaries')
    tasks = plan.get('tasks')
    sql = plan.get('sql')
    expected_sql = expected.get('sql')
    task_ok = isinstance(tasks, list) and set(expected.get('required_tasks', [])).issubset(set(tasks))
    sql_ok = isinstance(sql, dict) and isinstance(expected_sql, dict) and all(
        sql.get(key) == value for key, value in expected_sql.items()
    )
    return {'task_correct': bool(task_ok), 'sql_plan_correct': bool(sql_ok),
            'passed': bool(task_ok and sql_ok)}


def evaluate_cases(cases: list[dict], planner, frame) -> dict:
    if not cases:
        raise ValueError('At least one evaluation case required')
    results = []
    for case in cases:
        prompt = memory_aware_question(case['question'], case.get('context'))
        try:
            plan = planner(prompt, frame)
            score = score_plan(plan, case['expected'])
            results.append({'name': case['name'], **score, 'error': None})
        except Exception as exc:
            results.append({'name': case['name'], 'task_correct': False,
                            'sql_plan_correct': False, 'passed': False,
                            'error': type(exc).__name__})
    passed = sum(int(r['passed']) for r in results)
    return {'total': len(results), 'passed': passed, 'pass_rate': passed / len(results),
            'cases': results}
