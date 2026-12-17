import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from integrations import google_auth, google_oauth
from integrations.http import IntegrationError


class GoogleOAuthTests(unittest.TestCase):
    def setUp(self):
        google_oauth.disconnect()
        self.env = patch.dict('os.environ', {'GOOGLE_CLIENT_ID': 'client', 'GOOGLE_CLIENT_SECRET': 'secret'}, clear=True)
        self.env.start()

    def tearDown(self):
        google_oauth.disconnect()
        self.env.stop()

    def start(self):
        return parse_qs(urlparse(google_oauth.start('session', 'http://localhost:5180')).query)

    def test_authorize_and_exchange_with_pkce(self):
        query = self.start()
        self.assertEqual(query['code_challenge_method'], ['S256'])
        self.assertEqual(query['scope'], [google_oauth.SCOPE])
        result = {'refresh_token': 'refresh', 'scope': google_oauth.SCOPE}
        with patch('integrations.google_oauth.urlopen', return_value=BytesIO(json.dumps(result).encode())) as urlopen:
            self.assertEqual(google_oauth.finish('session', query['state'][0], 'code'), ('http://localhost:5180', True))
        self.assertIn(b'code_verifier=', urlopen.call_args.args[0].data)
        self.assertTrue(google_auth.configured())
        with self.assertRaises(IntegrationError):
            google_oauth.finish('session', query['state'][0], 'code')

    def test_wrong_session_denial_and_expiry(self):
        query = self.start()
        with self.assertRaises(IntegrationError):
            google_oauth.finish('another-session', query['state'][0], 'code')
        query = self.start()
        self.assertEqual(google_oauth.finish('session', query['state'][0], '', denied=True), ('http://localhost:5180', False))
        query = self.start()
        with patch('integrations.google_oauth.time.monotonic', return_value=10**12):
            with self.assertRaises(IntegrationError):
                google_oauth.finish('session', query['state'][0], 'code')

    def test_missing_refresh_token_does_not_connect(self):
        query = self.start()
        with patch('integrations.google_oauth.urlopen', return_value=BytesIO(b'{"access_token":"short"}')):
            with self.assertRaises(IntegrationError):
                google_oauth.finish('session', query['state'][0], 'code')
        self.assertFalse(google_auth.configured())


if __name__ == '__main__':
    unittest.main()
