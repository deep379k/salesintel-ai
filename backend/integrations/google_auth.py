"""Obtain short-lived Google access tokens from locally configured credentials."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from integrations.http import IntegrationError
from integrations import google_oauth


def configured():
    return bool(os.environ.get('GMAIL_ACCESS_TOKEN', '').strip()) or bool(google_oauth.session_refresh_token() and google_oauth.client_configured()) or all(
        os.environ.get(name, '').strip() for name in ('GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET', 'GOOGLE_REFRESH_TOKEN')
    )


def access_token():
    # A freshly connected account takes precedence over environment credentials.
    token = os.environ.get('GMAIL_ACCESS_TOKEN', '').strip()
    session_refresh = google_oauth.session_refresh_token()
    if token and not session_refresh:
        return token
    names = ('GOOGLE_CLIENT_ID', 'GOOGLE_CLIENT_SECRET', 'GOOGLE_REFRESH_TOKEN')
    values = [os.environ.get(name, '').strip() for name in names]
    values[2] = session_refresh or values[2]
    if not all(values):
        raise IntegrationError('Configure a Gmail access token or all three Google refresh credentials on the backend.')
    client_id, client_secret, refresh_token = values
    payload = urlencode({'client_id': client_id, 'client_secret': client_secret, 'refresh_token': refresh_token, 'grant_type': 'refresh_token'}).encode('utf-8')
    request = Request('https://oauth2.googleapis.com/token', data=payload, headers={'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json'}, method='POST')
    try:
        with urlopen(request, timeout=15) as response:
            data = json.load(response)
        token = data.get('access_token')
        if not isinstance(token, str) or not token.strip():
            raise ValueError('Missing access token')
        return token
    except (HTTPError, URLError, TimeoutError, OSError, ValueError):
        raise IntegrationError('Google token refresh failed. Check the local credentials and permissions.') from None
