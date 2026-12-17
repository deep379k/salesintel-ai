"""Classify saved follow-ups for the on-demand work queue."""
from datetime import datetime, timedelta, timezone


def followup_queue(rows, now=None):
    now = now or datetime.now(timezone.utc)
    overdue, upcoming, skipped = [], [], 0
    for row in rows:
        if row['status'] != 'Pending':
            continue
        try:
            due = datetime.fromisoformat(row['due_at'].replace('Z', '+00:00'))
            if due.tzinfo is None or due.utcoffset() is None:
                raise ValueError('Missing timezone')
            due = due.astimezone(timezone.utc)
        except (ValueError, TypeError, AttributeError):
            skipped += 1
            continue
        item = dict(row)
        item['due_at'] = due.isoformat()
        if due < now:
            overdue.append(item)
        elif due <= now + timedelta(days=7):
            upcoming.append(item)
    for group in (overdue, upcoming):
        group.sort(key=lambda item: (item['due_at'], item['id']))
    return {'overdue': overdue, 'upcoming': upcoming, 'excluded_invalid_dates': skipped, 'as_of': now.isoformat()}
