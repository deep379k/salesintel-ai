from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime, timezone
from database.connection import connection
from automation.scheduler import followup_queue
from automation.reminders import list_reminders

router = APIRouter()


@router.get('/api/automation/followup-queue')
def get_followup_queue():
    with connection() as db:
        rows = db.execute("SELECT f.id, f.lead_id, f.due_at, f.note, f.status, l.name AS lead_name, l.company AS lead_company FROM follow_ups f JOIN leads l ON l.id=f.lead_id WHERE f.status='Pending'").fetchall()
        unscheduled = db.execute("""SELECT l.id, l.name, l.company, l.status FROM leads l
            WHERE l.status IN ('New', 'Contacted', 'Qualified')
            AND NOT EXISTS (SELECT 1 FROM follow_ups f WHERE f.lead_id=l.id AND f.status='Pending')
            ORDER BY l.name, l.id""").fetchall()
    result = followup_queue(rows)
    result['without_followup'] = [dict(row) for row in unscheduled]
    return result


class ReminderSettings(BaseModel):
    enabled: bool


@router.get('/api/automation/reminders')
def get_reminders():
    with connection() as db:
        settings = db.execute('SELECT enabled, last_checked_at FROM automation_settings WHERE id=1').fetchone()
        return {'enabled': bool(settings['enabled']), 'last_checked_at': settings['last_checked_at'], 'reminders': list_reminders(db)}


@router.put('/api/automation/reminders/settings')
def update_settings(settings: ReminderSettings):
    with connection() as db:
        db.execute('UPDATE automation_settings SET enabled=? WHERE id=1', (int(settings.enabled),))
    return {'enabled': settings.enabled}


@router.post('/api/automation/reminders/{reminder_id}/dismiss')
def dismiss_reminder(reminder_id: int):
    with connection() as db:
        result = db.execute('UPDATE automation_reminders SET dismissed_at=? WHERE id=? AND dismissed_at IS NULL', (datetime.now(timezone.utc).isoformat(), reminder_id))
        if not result.rowcount:
            raise HTTPException(status_code=404, detail='Reminder not found or already dismissed')
    return {'dismissed': True}
