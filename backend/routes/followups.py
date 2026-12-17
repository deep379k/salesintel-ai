from fastapi import APIRouter, HTTPException
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection


from schemas.followups import FollowUpInput

router = APIRouter()


@router.get('/api/follow-ups')
def list_follow_ups():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT f.*, l.name AS lead_name, l.company AS lead_company FROM follow_ups f JOIN leads l ON l.id=f.lead_id ORDER BY f.due_at, f.id').fetchall()]

@router.post('/api/follow-ups', status_code=201)
def create_follow_up(item: FollowUpInput):
    with connection() as db:
        if not db.execute('SELECT 1 FROM leads WHERE id=?', (item.lead_id,)).fetchone():
            raise HTTPException(status_code=404, detail='Lead not found')
        cursor = db.execute('INSERT INTO follow_ups (lead_id, due_at, note, status) VALUES (?, ?, ?, ?)', (item.lead_id, item.due_at.isoformat(), item.note.strip(), item.status))
        return {'id': cursor.lastrowid}

@router.put('/api/follow-ups/{follow_up_id}')
def update_follow_up(follow_up_id: int, item: FollowUpInput):
    with connection() as db:
        if not db.execute('SELECT 1 FROM leads WHERE id=?', (item.lead_id,)).fetchone():
            raise HTTPException(status_code=404, detail='Lead not found')
        cursor = db.execute('UPDATE follow_ups SET lead_id=?, due_at=?, note=?, status=? WHERE id=?', (item.lead_id, item.due_at.isoformat(), item.note.strip(), item.status, follow_up_id))
        if not cursor.rowcount:
            raise HTTPException(status_code=404, detail='Follow-up not found')
        return {'id': follow_up_id}

@router.delete('/api/follow-ups/{follow_up_id}', status_code=204)
def delete_follow_up(follow_up_id: int):
    with connection() as db:
        if not db.execute('DELETE FROM follow_ups WHERE id=?', (follow_up_id,)).rowcount:
            raise HTTPException(status_code=404, detail='Follow-up not found')

