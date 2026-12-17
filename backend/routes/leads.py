from fastapi import APIRouter, HTTPException
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection


from schemas.leads import LeadInput, ImportInput

router = APIRouter()


def validate_customer(db, customer_id):
    if customer_id is not None and not db.execute('SELECT 1 FROM customers WHERE id=?', (customer_id,)).fetchone():
        raise HTTPException(status_code=422, detail='Selected customer no longer exists')

def clean(lead: LeadInput):
    data = lead.model_dump()
    for key in ('name', 'company', 'email'):
        data[key] = data[key].strip()
    if not data['name']:
        raise HTTPException(status_code=422, detail='Name is required')
    return data

@router.get('/api/leads')
def list_leads():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT l.*, c.name AS customer_name FROM leads l LEFT JOIN customers c ON c.id=l.customer_id ORDER BY l.id DESC').fetchall()]

@router.post('/api/leads', status_code=201)
def create_lead(lead: LeadInput):
    data = clean(lead)
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        validate_customer(db, data['customer_id'])
        cursor = db.execute('INSERT INTO leads (name, company, email, status, value, created_at, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?)', (data['name'], data['company'], data['email'], data['status'], data['value'], datetime.now(timezone.utc).isoformat(), data['customer_id']))
        return dict(db.execute('SELECT * FROM leads WHERE id = ?', (cursor.lastrowid,)).fetchone())

@router.put('/api/leads/{lead_id}')
def update_lead(lead_id: int, lead: LeadInput):
    data = clean(lead)
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        validate_customer(db, data['customer_id'])
        cursor = db.execute('UPDATE leads SET name=?, company=?, email=?, status=?, value=?, customer_id=? WHERE id=?', (data['name'], data['company'], data['email'], data['status'], data['value'], data['customer_id'], lead_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail='Lead not found')
        return dict(db.execute('SELECT * FROM leads WHERE id = ?', (lead_id,)).fetchone())

@router.delete('/api/leads/{lead_id}', status_code=204)
def delete_lead(lead_id: int):
    with connection() as db:
        if db.execute('SELECT 1 FROM follow_ups WHERE lead_id=? LIMIT 1', (lead_id,)).fetchone():
            raise HTTPException(status_code=409, detail='Remove this lead’s follow-ups before deleting the lead')
        if db.execute('DELETE FROM leads WHERE id=?', (lead_id,)).rowcount == 0:
            raise HTTPException(status_code=404, detail='Lead not found')


def classify_import(db, records):
    existing = {row['email'].strip().casefold() for row in db.execute("SELECT email FROM leads WHERE trim(email) <> ''")}
    seen = set()
    result = []
    for record in records:
        email = record['email'].strip().casefold()
        if email and email in existing:
            reason = 'Already in workspace'
        elif email and email in seen:
            reason = 'Repeated in file'
        else:
            reason = ''
        if email:
            seen.add(email)
        result.append(reason)
    return result

@router.post('/api/leads/import/preview')
def preview_import(payload: ImportInput):
    records = [clean(lead) for lead in payload.leads]
    with connection() as db:
        for record in records:
            validate_customer(db, record['customer_id'])
        return {'reasons': classify_import(db, records)}

@router.post('/api/leads/import', status_code=201)
def import_leads(payload: ImportInput):
    records = [clean(lead) for lead in payload.leads]
    now = datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        for record in records:
            validate_customer(db, record['customer_id'])
        reasons = classify_import(db, records)
        accepted = [r for r, reason in zip(records, reasons) if not reason]
        db.executemany('INSERT INTO leads (name, company, email, status, value, created_at, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?)', [(r['name'], r['company'], r['email'], r['status'], r['value'], now, r['customer_id']) for r in accepted])
    return {'imported': len(accepted), 'skipped': len(records) - len(accepted)}

