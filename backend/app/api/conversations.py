"""Opt-in, single-user development API for multi-turn analytics.

Requires DATACREW_ENABLE_CONVERSATIONS=1 and DATACREW_DEV_API_TOKEN.
Do not deploy as a multi-tenant public API without real authentication/authorization.
"""
import hmac
import json
import logging
import os
from pathlib import Path
from fastapi import APIRouter, File, Form, Header, HTTPException, UploadFile, Depends
from starlette.concurrency import run_in_threadpool
from backend.app.agents.unified_workflow import build_unified_graph, groq_unified_planner
from backend.app.agents.sql_workflow import read_dataset
from backend.app.services.dataset_registry import DatasetRegistry, DatasetRegistryError
from backend.app.services.conversation_memory import ConversationMemory
from backend.app.services.conversation_sessions import ConversationSessions, SessionNotFound
from backend.app.services.conversation_context import ConversationContext
from backend.app.services.ingestion import MAX_BYTES, DatasetError
from backend.app.services.analytics import AnalyticsError

router = APIRouter(prefix='/agent-analysis/conversations', tags=['Conversation Agents'])
logger = logging.getLogger(__name__)


def require_dev_token(x_datacrew_dev_token: str | None = Header(default=None)):
    expected = os.environ.get('DATACREW_DEV_API_TOKEN', '')
    if len(expected) < 24 or not x_datacrew_dev_token or not hmac.compare_digest(x_datacrew_dev_token, expected):
        raise HTTPException(status_code=403, detail='Development API token required')


def database_url():
    url = os.environ.get('DATABASE_URL')
    if url:
        return url
    path = Path('.env.checkpoint')
    if not path.is_file():
        raise RuntimeError('DATABASE_URL is not configured')
    for line in path.read_text(encoding='utf-8').splitlines():
        if line.startswith('DATABASE_URL='):
            return line.split('=', 1)[1].strip().strip('"').strip("'")
    raise RuntimeError('DATABASE_URL is not configured')


def services():
    registry = DatasetRegistry(Path('.datacrew/datasets'))
    url = database_url()
    memory = ConversationMemory(url)
    sessions = ConversationSessions(url, registry)
    memory.setup()
    sessions.setup()
    return registry, memory, sessions


def compact_evidence(output):
    evidence = {key: output.get(key) for key in ('discovery', 'quality', 'sql', 'statistics', 'validation')
                if output.get(key) is not None}
    insights = output.get('insights')
    if isinstance(insights, dict) and isinstance(insights.get('summary'), str):
        evidence['summary'] = insights['summary'][:1000]
    text = json.dumps(evidence, ensure_ascii=False, default=str, allow_nan=False)
    return text[:3900] if text else '{}'


def analyze(question, dataset_id, registry, memory_context=None):
    graph = build_unified_graph(groq_unified_planner, registry=registry, memory_context=memory_context)
    result = graph.invoke({'question': question, 'dataset_id': dataset_id}, config={'recursion_limit': 20})
    return {key: result.get(key) for key in ('plan', 'discovery', 'quality', 'sql', 'statistics',
                                             'visualization', 'validation', 'insights', 'trace')}


def start_conversation(question, filename, data):
    read_dataset(filename, data)
    registry, memory, sessions = services()
    meta = registry.register(filename, data)
    session_id = sessions.create(meta['dataset_id'])
    output = analyze(question, meta['dataset_id'], registry)
    memory.append(session_id, 'user', question)
    memory.append(session_id, 'assistant', compact_evidence(output))
    return {'session_id': session_id, 'dataset_id': meta['dataset_id'], 'status': 'completed', **output}


def follow_up(session_id, question):
    registry, memory, sessions = services()
    context = ConversationContext(sessions, memory).retrieve(session_id, question)
    output = analyze(question, context['dataset_id'], registry, memory_context=context)
    memory.append(session_id, 'user', question)
    memory.append(session_id, 'assistant', compact_evidence(output))
    return {'session_id': session_id, 'dataset_id': context['dataset_id'], 'status': 'completed', **output}


@router.post('/start', dependencies=[Depends(require_dev_token)])
async def start(file: UploadFile = File(...), question: str = Form(..., min_length=3, max_length=1000)):
    try:
        data = await file.read(MAX_BYTES + 1)
    finally:
        await file.close()
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail='File exceeds upload limit')
    try:
        return await run_in_threadpool(start_conversation, question, file.filename or '', data)
    except (DatasetError, DatasetRegistryError, AnalyticsError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception('Conversation start failed')
        raise HTTPException(status_code=503, detail='Conversation service unavailable') from exc


@router.post('/follow-up', dependencies=[Depends(require_dev_token)])
async def continue_conversation(session_id: str = Form(...), question: str = Form(..., min_length=3, max_length=1000)):
    try:
        return await run_in_threadpool(follow_up, session_id, question)
    except SessionNotFound as exc:
        raise HTTPException(status_code=404, detail='Session not found') from exc
    except (DatasetError, DatasetRegistryError, AnalyticsError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception('Conversation follow-up failed')
        raise HTTPException(status_code=503, detail='Conversation service unavailable') from exc
