from fastapi import APIRouter, HTTPException, Request
from io import BytesIO
from pypdf import PdfReader
from pypdf.errors import PdfReadError
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection
from ai_engine.rag.rag_pipeline import search_notes
from ai_engine.rag.embeddings import terms
from ai_engine.llm_client import answer_from_sources

import json
import re
import urllib.request
import urllib.error

from schemas.assistant import KnowledgeInput, KnowledgeSearch, WorkspaceQuestion, WorkspaceTextQuestion

router = APIRouter()

def extract_pdf_text(data):
    if len(data) > 5_000_000:
        raise ValueError('PDF must be smaller than 5 MB.')
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise ValueError('Password-protected PDFs are not supported.')
        if len(reader.pages) > 100:
            raise ValueError('PDF must have at most 100 pages.')
        text = '\n\n'.join(page.extract_text() or '' for page in reader.pages).strip()
    except (PdfReadError, EOFError, OSError, IndexError) as exc:
        raise ValueError('Could not read this PDF.') from exc
    if not text:
        raise ValueError('No text found. Scanned PDFs need OCR before importing.')
    if len(text) > 50000:
        raise ValueError('Extracted text exceeds the 50,000 character limit.')
    return text

@router.post('/api/knowledge/extract-pdf')
async def extract_pdf(request: Request):
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > 5_000_000:
            raise HTTPException(status_code=413, detail='PDF must be smaller than 5 MB.')
        chunks.append(chunk)
    try:
        return {'content': extract_pdf_text(b''.join(chunks))}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def clean_knowledge(item: KnowledgeInput):
    title, content = item.title.strip(), item.content.strip()
    if not title or not content:
        raise HTTPException(status_code=422, detail='Title and content are required')
    return title, content

@router.get('/api/knowledge')
def list_knowledge():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT * FROM knowledge_documents ORDER BY updated_at DESC, id DESC').fetchall()]

@router.post('/api/knowledge', status_code=201)
def create_knowledge(item: KnowledgeInput):
    title, content = clean_knowledge(item)
    now = datetime.now(timezone.utc).isoformat()
    with connection() as db:
        cursor = db.execute('INSERT INTO knowledge_documents (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)', (title, content, now, now))
        return dict(db.execute('SELECT * FROM knowledge_documents WHERE id=?', (cursor.lastrowid,)).fetchone())

@router.put('/api/knowledge/{document_id}')
def update_knowledge(document_id: int, item: KnowledgeInput):
    title, content = clean_knowledge(item)
    with connection() as db:
        cursor = db.execute('UPDATE knowledge_documents SET title=?, content=?, updated_at=? WHERE id=?', (title, content, datetime.now(timezone.utc).isoformat(), document_id))
        if not cursor.rowcount:
            raise HTTPException(status_code=404, detail='Note not found')
        return dict(db.execute('SELECT * FROM knowledge_documents WHERE id=?', (document_id,)).fetchone())

@router.delete('/api/knowledge/{document_id}', status_code=204)
def delete_knowledge(document_id: int):
    with connection() as db:
        if not db.execute('DELETE FROM knowledge_documents WHERE id=?', (document_id,)).rowcount:
            raise HTTPException(status_code=404, detail='Note not found')


@router.post('/api/knowledge/search')
def search_knowledge(payload: KnowledgeSearch):
    if not terms(payload.query):
        raise HTTPException(status_code=422, detail='Enter a word to search for')
    with connection() as db:
        return {'results': search_notes(db, payload.query, limit=10)}

@router.post('/api/assistant/ask')
def ask_assistant(payload: KnowledgeSearch):
    result = search_knowledge(payload)
    sources = result['results'][:4]
    if not sources:
        return {'answer': None, 'sources': [], 'message': 'No matching notes found. Add relevant notes or try different words.'}
    try:
        answer = answer_from_sources(payload.query, sources)
    except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError, OSError):
        raise HTTPException(status_code=503, detail='AI service is unavailable or its usage limit has been reached. Please try again later.')
    return {'answer': answer, 'sources': sources, 'message': None}

@router.get('/api/assistant/workspace-summary')
def assistant_workspace_summary():
    with connection() as db:
        lead_rows = db.execute('SELECT status, COUNT(*) AS count, COALESCE(SUM(value), 0) AS value FROM leads GROUP BY status').fetchall()
        transactions = db.execute('SELECT kind, COALESCE(SUM(amount), 0) AS amount FROM transactions GROUP BY kind').fetchall()
        customer_count = db.execute('SELECT COUNT(*) FROM customers').fetchone()[0]
        pending = db.execute("SELECT COUNT(*) FROM follow_ups WHERE status='Pending'").fetchone()[0]
    stages = {row['status']: {'count': row['count'], 'value': row['value']} for row in lead_rows}
    amounts = {row['kind']: row['amount'] for row in transactions}
    return {'lead_count': sum(row['count'] for row in lead_rows), 'stages': stages,
            'customer_count': customer_count, 'pending_followups': pending,
            'sales': amounts.get('Sale', 0), 'expenses': amounts.get('Expense', 0)}



def route_workspace_question(question: str):
    text = re.sub(r'[^\w]+', ' ', question.casefold()).strip()
    # Match complete questions so unsupported filters can never be silently dropped.
    text = re.sub(r'\bfollowups\b', 'follow ups', text)
    text = re.sub(r'^(?:please )?(?:tell me about|tell me|show me about|show me|show|give me|what are|what is|what s|whats|how much is|how much are) ', '', text)
    text = re.sub(r'^(?:my|the) ', '', text)
    text = re.sub(r' (?:for all time|of all time|all time|overall)$', '', text)
    patterns = {
        'sales': r'(?:total |recorded |total recorded )?(?:sales|revenue)(?: total)?|how much (?:have i sold|sales have i recorded)',
        'expenses': r'(?:total |recorded |total recorded )?(?:expenses|costs|spending)(?: total)?|how much have i spent',
        'net': r'(?:total |recorded )?(?:net result|net)|sales minus expenses',
        'leads': r'(?:total |number of |count of |all )?leads|how many leads (?:do i have|are there|have i got)',
        'customers': r'(?:total |number of |count of |all )?(?:customers|clients)|how many (?:customers|clients) (?:do i have|are there|have i got)',
        'followups': r'(?:total |number of |count of )?pending follow ups|how many (?:follow ups are pending|pending follow ups (?:do i have|are there))',
        'completed_followups': r'(?:total |number of |count of )?completed follow ups|how many (?:follow ups are completed|completed follow ups (?:do i have|are there))',
        'pipeline': r'(?:total )?open pipeline value|value of (?:my |the )?open pipeline',
        'campaigns': r'(?:total |number of |count of |all )?campaigns|how many campaigns (?:do i have|are there|have i got)',
    }
    for stage in ('new', 'contacted', 'qualified', 'won', 'lost'):
        patterns[f'{stage}_leads'] = rf'(?:total |number of |count of )?{stage} leads|how many {stage} leads (?:do i have|are there)|how many leads are {stage}'
    for status in ('draft', 'planned', 'active', 'completed'):
        patterns[f'{status}_campaigns'] = rf'(?:total |number of |count of )?{status} campaigns|how many {status} campaigns (?:do i have|are there)|how many campaigns are {status}'
    return next((metric for metric, pattern in patterns.items() if re.fullmatch(pattern, text)), None)

@router.post('/api/assistant/workspace-question')
def assistant_workspace_question(payload: WorkspaceQuestion):
    data = assistant_workspace_summary()
    stages = data['stages']
    open_stages = ('New', 'Contacted', 'Qualified')
    answers = {
        'sales': ('Recorded sales', data['sales'], 'Sum of all recorded Sale transactions.'),
        'expenses': ('Recorded expenses', data['expenses'], 'Sum of all recorded Expense transactions.'),
        'net': ('Net result', data['sales'] - data['expenses'], 'Recorded sales minus recorded expenses.'),
        'leads': ('Total leads', data['lead_count'], 'Count of all saved leads.'),
        'customers': ('Total customers', data['customer_count'], 'Count of all saved customer records.'),
        'followups': ('Pending follow-ups', data['pending_followups'], 'Count of follow-ups marked Pending.'),
        'pipeline': ('Open pipeline value', sum(stages.get(stage, {}).get('value', 0) for stage in open_stages), 'Sum of lead values in New, Contacted, and Qualified stages; not recorded sales.'),
    }
    for stage in ('New', 'Contacted', 'Qualified', 'Won', 'Lost'):
        answers[f'{stage.lower()}_leads'] = (f'{stage} leads', stages.get(stage, {}).get('count', 0), f'Count of saved leads in the {stage} stage.')
    if payload.metric == 'completed_followups':
        with connection() as db:
            count = db.execute("SELECT COUNT(*) FROM follow_ups WHERE status='Completed'").fetchone()[0]
        answers['completed_followups'] = ('Completed follow-ups', count, 'Count of follow-ups currently marked Completed.')
    label, value, explanation = answers[payload.metric]
    return {'label': label, 'value': value, 'explanation': explanation,
            'value_type': 'count' if payload.metric in ('leads', 'customers', 'followups', 'completed_followups') or payload.metric.endswith('_leads') else 'amount',
            'period': 'All time'}

@router.post('/api/assistant/workspace-text-question')
def assistant_workspace_text_question(payload: WorkspaceTextQuestion):
    if (payload.start_date is None) != (payload.end_date is None):
        raise HTTPException(status_code=422, detail='Choose both a start and end date.')
    if payload.start_date and payload.start_date > payload.end_date:
        raise HTTPException(status_code=422, detail='The start date must not be after the end date.')
    metric = route_workspace_question(payload.question)
    if metric is None:
        return {'supported': False, 'message': 'Try a total for sales, expenses, net result, customers, leads, campaigns, follow-ups, or open pipeline value. Only the listed date filters are supported; other breakdowns are not supported yet.'}
    if metric == 'campaigns' or metric.endswith('_campaigns'):
        status = metric.removesuffix('_campaigns').title() if metric != 'campaigns' else None
        where, params = [], []
        if status:
            where.append('status = ?')
            params.append(status)
        if payload.start_date:
            where.append("start_date <> '' AND start_date BETWEEN ? AND ?")
            params.extend((payload.start_date.isoformat(), payload.end_date.isoformat()))
        with connection() as db:
            count = db.execute('SELECT COUNT(*) FROM campaigns' + (' WHERE ' + ' AND '.join(where) if where else ''), params).fetchone()[0]
        label = f'{status} campaigns' if status else 'Total campaigns'
        explanation = f'Count of saved campaigns{f" currently marked {status}" if status else ""}.'
        period = 'All time'
        if payload.start_date:
            explanation += ' Filtered by campaign start date; campaigns without a start date are excluded.'
            period = f'{payload.start_date.isoformat()} to {payload.end_date.isoformat()} (inclusive)'
        return {'supported': True, 'metric': metric, 'answer': {'label': label, 'value': count, 'explanation': explanation, 'value_type': 'count', 'period': period}}
    if payload.start_date:
        start, end = payload.start_date.isoformat(), payload.end_date.isoformat()
        if metric == 'pipeline':
            with connection() as db:
                value = db.execute("SELECT COALESCE(SUM(value), 0) FROM leads WHERE status IN ('New', 'Contacted', 'Qualified') AND substr(created_at, 1, 10) BETWEEN ? AND ?", (start, end)).fetchone()[0]
            return {'supported': True, 'metric': metric, 'answer': {'label': 'Open pipeline value', 'value': value, 'explanation': 'Sum of values for leads created during the selected dates (UTC) that are currently New, Contacted, or Qualified. This is not recorded sales.', 'value_type': 'amount', 'period': f'{start} to {end} (inclusive)'}}
        if metric in ('followups', 'completed_followups'):
            status = 'Pending' if metric == 'followups' else 'Completed'
            with connection() as db:
                rows = db.execute('SELECT due_at FROM follow_ups WHERE status = ?', (status,)).fetchall()
                count = 0
                for row in rows:
                    try:
                        due = datetime.fromisoformat(row['due_at'].replace('Z', '+00:00'))
                        if due.tzinfo is None:
                            due = due.replace(tzinfo=timezone.utc)
                        if payload.start_date <= due.astimezone(timezone.utc).date() <= payload.end_date:
                            count += 1
                    except (ValueError, TypeError, AttributeError):
                        continue
            return {'supported': True, 'metric': metric, 'answer': {'label': f'{status} follow-ups due', 'value': count, 'explanation': f'Count of follow-ups due during the selected dates (UTC) and currently marked {status}.', 'value_type': 'count', 'period': f'{start} to {end} (inclusive)'}}
        if metric in ('leads', 'customers') or metric.endswith('_leads'):
            with connection() as db:
                if metric == 'customers':
                    count = db.execute('SELECT COUNT(*) FROM customers WHERE substr(created_at, 1, 10) BETWEEN ? AND ?', (start, end)).fetchone()[0]
                    label, explanation = 'Customers created', 'Count of customer records created during the selected dates (UTC).'
                else:
                    stage = metric.removesuffix('_leads').title() if metric.endswith('_leads') else None
                    if stage:
                        count = db.execute('SELECT COUNT(*) FROM leads WHERE substr(created_at, 1, 10) BETWEEN ? AND ? AND status = ?', (start, end, stage)).fetchone()[0]
                        label, explanation = f'{stage} leads created', f'Count of leads created during the selected dates (UTC) that are currently in the {stage} stage.'
                    else:
                        count = db.execute('SELECT COUNT(*) FROM leads WHERE substr(created_at, 1, 10) BETWEEN ? AND ?', (start, end)).fetchone()[0]
                        label, explanation = 'Leads created', 'Count of lead records created during the selected dates (UTC).'
            return {'supported': True, 'metric': metric, 'answer': {'label': label, 'value': count, 'explanation': explanation, 'value_type': 'count', 'period': f'{start} to {end} (inclusive)'}}
        if metric not in ('sales', 'expenses', 'net'):
            return {'supported': False, 'message': 'Date filters are available for sales, expenses, net result, leads, customers, and pending or completed follow-ups. Clear the dates for other questions.'}
        with connection() as db:
            rows = db.execute('SELECT kind, COALESCE(SUM(amount), 0) AS amount FROM transactions WHERE transaction_date >= ? AND transaction_date <= ? GROUP BY kind', (start, end)).fetchall()
        amounts = {row['kind']: row['amount'] for row in rows}
        sales, expenses = amounts.get('Sale', 0), amounts.get('Expense', 0)
        values = {'sales': ('Recorded sales', sales, 'Sum of recorded Sale transactions.'), 'expenses': ('Recorded expenses', expenses, 'Sum of recorded Expense transactions.'), 'net': ('Net result', sales - expenses, 'Recorded sales minus recorded expenses.')}
        label, value, explanation = values[metric]
        return {'supported': True, 'metric': metric, 'answer': {'label': label, 'value': value, 'explanation': explanation, 'value_type': 'amount', 'period': f'{start} to {end} (inclusive)'}}
    return {'supported': True, 'metric': metric, 'answer': assistant_workspace_question(WorkspaceQuestion(metric=metric))}
