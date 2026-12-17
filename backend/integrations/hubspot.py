"""Read one page of contacts from HubSpot."""
from urllib.parse import urlencode
from integrations.http import request_json


def list_contacts(token, after=None):
    params = {'limit': 100, 'properties': 'firstname,lastname,email,company'}
    if after:
        params['after'] = after
    data = request_json('https://api.hubapi.com/crm/v3/objects/contacts?' + urlencode(params), token)
    contacts = []
    skipped = 0
    for row in data.get('results', []):
        props = row.get('properties') or {}
        name = ' '.join(str(props.get(k) or '').strip() for k in ('firstname', 'lastname')).strip()
        email = str(props.get('email') or '').strip()
        company = str(props.get('company') or '').strip()
        if not name or len(name) > 120 or len(email) > 254 or len(company) > 120:
            skipped += 1
            continue
        contacts.append({'id': str(row.get('id', '')), 'name': name, 'email': email, 'company': company})
    return {'contacts': contacts, 'skipped': skipped, 'after': (data.get('paging') or {}).get('next', {}).get('after')}
