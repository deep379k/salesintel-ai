import asyncio
import unittest
from unittest.mock import patch
from starlette.requests import Request
from starlette.responses import Response
from main import protect_api

class AccessControlTest(unittest.TestCase):
    def check(self, method, path, user):
        request = Request({'type': 'http', 'method': method, 'path': path, 'headers': [(b'origin', b'http://localhost:5180')], 'query_string': b'', 'server': ('localhost', 8000), 'scheme': 'http'})
        async def next_call(request): return Response(status_code=204)
        with patch('main.current_user', return_value=user):
            return asyncio.run(protect_api(request, next_call)).status_code
    def test_guest_can_read_but_not_edit(self):
        self.assertEqual(self.check('GET', '/api/leads', None), 204)
        self.assertEqual(self.check('POST', '/api/assistant/workspace-question', None), 204)
        self.assertEqual(self.check('POST', '/api/leads', None), 401)
        self.assertEqual(self.check('GET', '/api/auth/admin/requests', None), 401)
    def test_viewer_cannot_edit_or_approve(self):
        viewer = {'role':'viewer'}
        self.assertEqual(self.check('GET', '/api/leads', viewer), 204)
        self.assertEqual(self.check('POST', '/api/assistant/workspace-question', viewer), 204)
        self.assertEqual(self.check('POST', '/api/leads', viewer), 204)
        self.assertEqual(self.check('GET', '/api/auth/admin/requests', viewer), 403)
        self.assertEqual(self.check('POST', '/api/auth/logout', viewer), 204)
    def test_admin_can_edit_and_approve(self):
        self.assertEqual(self.check('POST', '/api/leads', {'role':'admin'}), 204)
        self.assertEqual(self.check('GET', '/api/auth/admin/requests', {'role':'admin'}), 204)

if __name__ == '__main__': unittest.main()
