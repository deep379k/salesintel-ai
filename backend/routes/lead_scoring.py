from fastapi import APIRouter
from database.connection import connection
from ai_engine.ml.lead_scoring import score_lead

router = APIRouter()


@router.get('/api/lead-scores')
def list_lead_scores():
    with connection() as db:
        leads = db.execute("SELECT id, name, company, email, status, customer_id FROM leads WHERE status IN ('New', 'Contacted', 'Qualified') ORDER BY id DESC").fetchall()
    scores = [score_lead(lead) for lead in leads]
    return sorted(scores, key=lambda lead: (-lead['score'], lead['name'].casefold(), lead['id']))
