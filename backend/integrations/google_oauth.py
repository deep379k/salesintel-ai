"""Temporary, session-bound Google OAuth authorization for the local app."""
import base64
import hashlib
import json
import os
import secrets
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from integrations.http import IntegrationError

REDIRECT_URI = 'http://localhost:8000/api/integrations/gmail/callback'
SCOPE = 'https://www.googleapis.com/auth/gmail.compose'
_lock = threading.Lock()
_pending = {}
_refresh_token = None


def client_configured():
    return bool(os.getenv('GOOGLE_CLIENT_ID', '').strip() and os.getenv('GOOGLE_CLIENT_SECRET', '').strip())


def start(session_token, frontend_origin):
    if not client_configured():
        raise IntegrationError('Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in the backend environment first.')
    state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode('ascii')).digest()).rstrip(b'=').decode('ascii')
    session_hash = hashlib.sha256(session_token.encode()).hexdigest()
    with _lock:
        now = time.monotonic()
        _pending.clear()  # This local app supports one active authorization attempt.
        _pending[state] = (session_hash, verifier, frontend_origin, now + 600)
    params = {'client_id': os.environ['GOOGLE_CLIENT_ID'].strip(), 'redirect_uri': REDIRECT_URI, 'response_type': 'code', 'scope': SCOPE, 'access_type': 'offline', 'prompt': 'consent', 'state': state, 'code_challenge': challenge, 'code_challenge_method': 'S256'}
    return 'https://accounts.google.com/o/oauth2/v2/auth?' + urlencode(params)


def finish(session_token, state, code, denied=False):
    global _refresh_token
    with _lock:
        entry = _pending.pop(state, None)
    session_hash = hashlib.sha256(session_token.encode()).hexdigest()
    if not entry or not secrets.compare_digest(entry[0], session_hash) or time.monotonic() > entry[3]:
        raise IntegrationError('Authorization expired or does not match this session. Please start again.')
    if denied:
        return entry[2], False
    if not code or len(code) > 4096:
        raise IntegrationError('Google did not return a valid authorization code.')
    data = urlencode({'client_id': os.environ['GOOGLE_CLIENT_ID'].strip(), 'client_secret': os.environ['GOOGLE_CLIENT_SECRET'].strip(), 'code': code, 'code_verifier': entry[1], 'grant_type': 'authorization_code', 'redirect_uri': REDIRECT_URI}).encode('utf-8')
    request = Request('https://oauth2.googleapis.com/token', data=data, headers={'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'}, method='POST')
    try:
        with urlopen(request, timeout=15) as response:
            result = json.load(response)
        refresh = result.get('refresh_token')
        if not isinstance(refresh, str) or not refresh.strip():
            raise ValueError('No refresh token')
        if result.get('scope') and SCOPE not in result['scope'].split():
            raise ValueError('Gmail scope was not granted')
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        raise IntegrationError('Google authorization failed or no refresh token was returned. Try connecting again.') from None
    with _lock:
        _refresh_token = refresh
    return entry[2], True


def session_refresh_token():
    with _lock:
        return _refresh_token


def disconnect():
    global _refresh_token
    with _lock:
        _refresh_token = None
        _pending.clear()
