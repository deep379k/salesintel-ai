import base64
import json
import unittest
from email import message_from_bytes
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

from integrations import gmail, hubspot, google_auth
from integrations.http import IntegrationError, request_json
from schemas.integrations import DraftInput
from pydantic import ValidationError


class IntegrationTests(unittest.TestCase):
    def test_gmail_builds_draft_mime(self):
        with patch('integrations.gmail.request_json', return_value={'id': 'draft-1'}) as request:
            self.assertEqual(gmail.create_draft('secret', 'person@example.com', 'Hello', 'A message'), {'id': 'draft-1'})
        args = request.call_args.args
        self.assertEqual(args[0], 'https://gmail.googleapis.com/gmail/v1/users/me/drafts')
        message = message_from_bytes(base64.urlsafe_b64decode(args[2]['message']['raw']))
        self.assertEqual(message['To'], 'person@example.com')
        self.assertEqual(message['Subject'], 'Hello')
        self.assertIn('A message', message.get_payload())

    def test_rejects_header_injection(self):
        with self.assertRaises(ValidationError):
            DraftInput(recipient='a@example.com\nBcc: b@example.com', subject='Hi', body='Hello')
        with self.assertRaises(ValidationError):
            DraftInput(recipient='a@example.com', subject='Hi\nBcc: b@example.com', body='Hello')

    def test_hubspot_mapping_and_pagination(self):
        response = {'results': [{'id':'1', 'properties': {'firstname':'Ada', 'lastname':'Lovelace', 'email':'ada@example.com', 'company':'Analytical'}}, {'id':'2', 'properties': {}}], 'paging': {'next': {'after':'next+page'}}}
        with patch('integrations.hubspot.request_json', return_value=response) as request:
            page = hubspot.list_contacts('secret', 'prior+page')
        self.assertIn('after=prior%2Bpage', request.call_args.args[0])
        self.assertEqual(page['contacts'][0]['name'], 'Ada Lovelace')
        self.assertEqual(page['skipped'], 1)
        self.assertEqual(page['after'], 'next+page')

    def test_errors_do_not_expose_service_response(self):
        error = HTTPError('https://example.test', 401, 'secret token', {}, BytesIO(b'secret token'))
        with patch('integrations.http.urlopen', side_effect=error):
            with self.assertRaises(IntegrationError) as raised:
                request_json('https://example.test', 'secret token')
        self.assertNotIn('secret', str(raised.exception))

    def test_http_sends_bearer_token(self):
        response = BytesIO(json.dumps({'results': []}).encode())
        with patch('integrations.http.urlopen', return_value=response) as urlopen:
            self.assertEqual(request_json('https://example.test', 'token'), {'results': []})
        self.assertEqual(urlopen.call_args.args[0].get_header('Authorization'), 'Bearer token')

    def test_google_refresh_uses_configured_credentials_without_exposing_them(self):
        env = {'GOOGLE_CLIENT_ID': 'client', 'GOOGLE_CLIENT_SECRET': 'secret', 'GOOGLE_REFRESH_TOKEN': 'refresh'}
        with patch.dict('os.environ', env, clear=True), patch('integrations.google_auth.urlopen', return_value=BytesIO(b'{"access_token":"fresh"}')) as urlopen:
            self.assertTrue(google_auth.configured())
            self.assertEqual(google_auth.access_token(), 'fresh')
            req = urlopen.call_args.args[0]
            self.assertEqual(req.full_url, 'https://oauth2.googleapis.com/token')
            self.assertIn(b'grant_type=refresh_token', req.data)

    def test_google_refresh_failure_does_not_expose_credentials(self):
        env = {'GOOGLE_CLIENT_ID': 'client', 'GOOGLE_CLIENT_SECRET': 'secret', 'GOOGLE_REFRESH_TOKEN': 'refresh'}
        with patch.dict('os.environ', env, clear=True), patch('integrations.google_auth.urlopen', side_effect=HTTPError('https://example.test', 400, 'secret', {}, None)):
            with self.assertRaises(IntegrationError) as raised:
                google_auth.access_token()
        self.assertNotIn('secret', str(raised.exception))


if __name__ == '__main__':
    unittest.main()
