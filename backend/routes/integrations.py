import os
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from integrations import gmail, hubspot, google_auth, google_oauth
from integrations.http import IntegrationError
from schemas.integrations import DraftInput

router = APIRouter(prefix='/api/integrations', tags=['integrations'])


def token_for(name):
    token = os.environ.get(name, '').strip()
    if not token:
        raise HTTPException(status_code=503, detail=f'{name} is not configured on the backend.')
    return token


@router.get('/status')
def status():
    return {'gmail_configured': google_auth.configured(), 'gmail_oauth_ready': google_oauth.client_configured(), 'gmail_session_connected': bool(google_oauth.session_refresh_token()), 'hubspot_configured': bool(os.environ.get('HUBSPOT_ACCESS_TOKEN', '').strip())}


@router.post('/gmail/connect')
def connect(request: Request):
    try:
        return {'url': google_oauth.start(request.cookies.get('salesintel_session', ''), request.headers['origin'])}
    except IntegrationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from None


@router.get('/gmail/callback')
def callback(request: Request, state: str = Query(default='', max_length=128), code: str = Query(default='', max_length=4096), error: str = Query(default='', max_length=200)):
    try:
        origin, connected = google_oauth.finish(request.cookies.get('salesintel_session', ''), state, code, bool(error))
    except IntegrationError as exc:
        raise HTTPException(status_code=400, detail=str(exc), headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'}) from None
    return RedirectResponse(origin + ('/?gmail=connected' if connected else '/?gmail=cancelled'), status_code=303, headers={'Cache-Control': 'no-store', 'Referrer-Policy': 'no-referrer'})


@router.post('/gmail/disconnect')
def disconnect():
    google_oauth.disconnect()
    return {'disconnected': True}


@router.get('/hubspot/contacts')
def contacts(after: str | None = Query(default=None, max_length=512)):
    token = token_for('HUBSPOT_ACCESS_TOKEN')
    try:
        return hubspot.list_contacts(token, after)
    except IntegrationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None


@router.post('/gmail/drafts', status_code=201)
def draft(payload: DraftInput):
    try:
        token = google_auth.access_token()
        return gmail.create_draft(token, payload.recipient, payload.subject, payload.body)
    except IntegrationError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from None
