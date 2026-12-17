"""Small local background worker, owned by the FastAPI application lifespan."""
import asyncio
import logging
from datetime import datetime, timezone
from database.connection import connection
from automation.reminders import create_due_reminders

logger = logging.getLogger(__name__)
INTERVAL_SECONDS = 30


def run_check():
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        settings = db.execute('SELECT enabled FROM automation_settings WHERE id=1').fetchone()
        if not settings or not settings['enabled']:
            return
        create_due_reminders(db)
        db.execute('UPDATE automation_settings SET last_checked_at=? WHERE id=1', (datetime.now(timezone.utc).isoformat(),))


async def run_worker():
    while True:
        try:
            await asyncio.to_thread(run_check)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception('Follow-up reminder check failed')
        await asyncio.sleep(INTERVAL_SECONDS)
