import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from main import app

ORIGIN = {'Origin': 'http://localhost:5180'}

def sample_pdf():
    writer = PdfWriter(); page = writer.add_blank_page(width=300, height=300)
    font = writer._add_object(DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')}))
    page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
    stream = DecodedStreamObject(); stream.set_data(b'BT /F1 12 Tf 20 100 Td (Demo delivery takes five days.) Tj ET')
    page[NameObject('/Contents')] = writer._add_object(stream)
    output = BytesIO(); writer.write(output); return output.getvalue()

class UserJourneyTest(unittest.TestCase):
    def test_guest_registration_admin_and_ai(self):
        with tempfile.TemporaryDirectory() as temporary, patch('database.connection.DB_PATH', Path(temporary) / 'journey.db'), patch.dict('os.environ', {'SALESINTEL_DB_ENGINE': 'sqlite'}):
            with TestClient(app, headers=ORIGIN) as guest, TestClient(app, headers=ORIGIN) as admin, TestClient(app, headers=ORIGIN) as viewer:
                credentials = {'username':'admin', 'password':'testing-password-123'}
                new_user = {'username':'viewer', 'password':'testing-password-456'}
                lead = {'name':'Test lead', 'status':'New', 'value':1000}
                self.assertEqual(guest.get('/api/leads').status_code, 200)
                self.assertEqual(guest.post('/api/leads', json=lead).status_code, 401)
                self.assertEqual(admin.post('/api/auth/setup', json=credentials).status_code, 201)
                with patch.dict('os.environ', {'SALESINTEL_DISABLE_SETUP':'true'}):
                    self.assertEqual(guest.post('/api/auth/setup', json={'username':'other', 'password':'another-password-123'}).status_code, 403)
                self.assertEqual(admin.post('/api/auth/login', json=credentials).status_code, 200)
                with patch.dict('os.environ', {'SALESINTEL_SECURE_COOKIES':'true'}):
                    secure_login = guest.post('/api/auth/login', json=credentials)
                    self.assertIn('Secure', secure_login.headers['set-cookie'])
                self.assertEqual(viewer.post('/api/auth/register', json=new_user).status_code, 201)
                self.assertEqual(viewer.post('/api/auth/login', json=new_user).status_code, 401)
                requests = admin.get('/api/auth/admin/requests').json()
                self.assertEqual(len(requests), 1)
                self.assertEqual(admin.post(f"/api/auth/admin/requests/{requests[0]['id']}/approve").status_code, 200)
                self.assertEqual(viewer.post('/api/auth/login', json=new_user).json()['role'], 'viewer')
                self.assertEqual(viewer.post('/api/leads', json=lead).status_code, 201)
                self.assertEqual(viewer.get('/api/auth/admin/requests').status_code, 403)
                self.assertEqual(admin.post('/api/leads', json=lead).status_code, 201)
                self.assertEqual(len(viewer.get('/api/leads').json()), 2)
                extracted = admin.post('/api/knowledge/extract-pdf', content=sample_pdf(), headers={'Content-Type':'application/pdf'})
                self.assertEqual(extracted.status_code, 200)
                note = {'title':'Demo delivery', 'content':extracted.json()['content']}
                self.assertEqual(admin.post('/api/knowledge', json=note).status_code, 201)
                with patch('routes.assistant.answer_from_sources', return_value='Delivery takes five days. [1]'):
                    answer = viewer.post('/api/assistant/ask', json={'query':'delivery days'})
                self.assertEqual(answer.status_code, 200)
                self.assertIn('five days', answer.json()['answer'])
                self.assertTrue(answer.json()['sources'])
                self.assertEqual(viewer.get('/api/lead-scores').status_code, 200)
                self.assertEqual(viewer.get('/api/ai/analytics').status_code, 200)
                self.assertEqual(viewer.post('/api/auth/logout').status_code, 200)

if __name__ == '__main__': unittest.main()
