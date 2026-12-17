from fastapi import APIRouter, HTTPException
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection


from schemas.campaigns import CampaignInput

router = APIRouter()


def clean_campaign(item: CampaignInput):
    from datetime import date
    data = item.model_dump()
    data['name'] = data['name'].strip()
    data['notes'] = data['notes'].strip()
    if not data['name']:
        raise HTTPException(status_code=422, detail='Campaign name is required')
    if data['start_date']:
        try:
            if date.fromisoformat(data['start_date']).isoformat() != data['start_date']:
                raise ValueError()
        except ValueError:
            raise HTTPException(status_code=422, detail='Enter a valid start date')
    return data

@router.get('/api/campaigns')
def list_campaigns():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT * FROM campaigns ORDER BY id DESC').fetchall()]

@router.post('/api/campaigns', status_code=201)
def create_campaign(item: CampaignInput):
    data = clean_campaign(item)
    with connection() as db:
        cursor = db.execute('INSERT INTO campaigns (name, channel, status, start_date, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)', (data['name'], data['channel'], data['status'], data['start_date'], data['notes'], datetime.now(timezone.utc).isoformat()))
        return dict(db.execute('SELECT * FROM campaigns WHERE id=?', (cursor.lastrowid,)).fetchone())

@router.put('/api/campaigns/{campaign_id}')
def update_campaign(campaign_id: int, item: CampaignInput):
    data = clean_campaign(item)
    with connection() as db:
        cursor = db.execute('UPDATE campaigns SET name=?, channel=?, status=?, start_date=?, notes=? WHERE id=?', (data['name'], data['channel'], data['status'], data['start_date'], data['notes'], campaign_id))
        if not cursor.rowcount:
            raise HTTPException(status_code=404, detail='Campaign not found')
        return dict(db.execute('SELECT * FROM campaigns WHERE id=?', (campaign_id,)).fetchone())

@router.delete('/api/campaigns/{campaign_id}', status_code=204)
def delete_campaign(campaign_id: int):
    with connection() as db:
        if not db.execute('DELETE FROM campaigns WHERE id=?', (campaign_id,)).rowcount:
            raise HTTPException(status_code=404, detail='Campaign not found')

