"""Small, fixed-destination JSON HTTP helper for external integrations."""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class IntegrationError(Exception):
    pass


def request_json(url, token, payload=None):
    body = None if payload is None else json.dumps(payload).encode('utf-8')
    request = Request(url, data=body, headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json', 'Content-Type': 'application/json'}, method='GET' if body is None else 'POST')
    try:
        with urlopen(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise IntegrationError('Authorization failed. Check the access token and required permissions.') from None
        if exc.code == 429:
            raise IntegrationError('The service is rate limiting requests. Please try again later.') from None
        raise IntegrationError('The service could not complete the request. Please try again later.') from None
    except (URLError, TimeoutError, OSError, ValueError):
        raise IntegrationError('Could not reach the service or read its response.') from None
