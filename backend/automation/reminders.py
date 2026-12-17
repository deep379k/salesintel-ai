"""Persist due follow-up reminders; never send external messages."""
from datetime import datetime, timezone


def create_due_reminders(db, now=None):
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('A timezone-aware current time is required')
    now = now.astimezone(timezone.utc)
    created = 0
    for row in db.execute("SELECT id, due_at FROM follow_ups WHERE status = 'Pending'").fetchall():
        try:
            due = datetime.fromisoformat(row['due_at'].replace('Z', '+00:00'))
            if due.tzinfo is None or due.utcoffset() is None:
                continue
            if due.astimezone(timezone.utc) > now:
                continue
        except (ValueError, TypeError, AttributeError):
            continue
        cursor = db.execute('INSERT OR IGNORE INTO automation_reminders (follow_up_id, due_at, created_at) VALUES (?, ?, ?)', (row['id'], row['due_at'], now.isoformat()))
        created += cursor.rowcount
    return created


def list_reminders(db):
    return [dict(row) for row in db.execute("""SELECT r.id, r.follow_up_id, r.created_at, r.dismissed_at, f.due_at, f.note,
        l.name AS lead_name, l.company AS lead_company
        FROM automation_reminders r JOIN follow_ups f ON f.id=r.follow_up_id AND f.due_at=r.due_at
        JOIN leads l ON l.id=f.lead_id
        WHERE f.status='Pending' AND r.dismissed_at IS NULL ORDER BY r.created_at DESC, r.id DESC""")]
