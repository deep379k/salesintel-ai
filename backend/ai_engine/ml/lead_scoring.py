"""Explainable lead-readiness rules; this is not a trained prediction model."""

STAGE_POINTS = {'New': 20, 'Contacted': 40, 'Qualified': 60}


def score_lead(lead):
    if lead['status'] not in STAGE_POINTS:
        return None
    factors = [
        {'label': f"Stage: {lead['status']}", 'points': STAGE_POINTS[lead['status']]},
        {'label': 'Email provided', 'points': 20 if (lead['email'] or '').strip() else 0},
        {'label': 'Company provided', 'points': 10 if (lead['company'] or '').strip() else 0},
        {'label': 'Customer linked', 'points': 10 if lead['customer_id'] is not None else 0},
    ]
    suggestions = []
    if not (lead['email'] or '').strip(): suggestions.append('Add an email address for follow-up.')
    if not (lead['company'] or '').strip(): suggestions.append('Add the company name.')
    if lead['customer_id'] is None: suggestions.append('Link a customer when appropriate.')
    if lead['status'] == 'New': suggestions.append('Contact this lead and update its stage after a real interaction.')
    return {'id': lead['id'], 'name': lead['name'], 'company': lead['company'], 'suggestions': suggestions,
            'status': lead['status'], 'score': sum(item['points'] for item in factors),
            'factors': factors}
