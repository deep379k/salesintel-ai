import json
import unittest
from io import BytesIO
from unittest.mock import patch
from ai_engine.llm_client import answer_from_sources

class HostedAITest(unittest.TestCase):
    def test_groq_uses_server_key_and_returns_answer(self):
        response = BytesIO(json.dumps({'choices': [{'message': {'content': 'Five days [1]'}}]}).encode())
        with patch.dict('os.environ', {'SALESINTEL_AI_PROVIDER': 'groq', 'GROQ_API_KEY': 'test-key'}, clear=True), patch('urllib.request.urlopen', return_value=response) as request:
            result = answer_from_sources('Delivery?', [{'title':'Shipping', 'snippet':'Five days'}])
        self.assertEqual(result, 'Five days [1]')
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, 'https://api.groq.com/openai/v1/chat/completions')
        self.assertEqual(sent.get_header('Authorization'), 'Bearer test-key')
        self.assertIn('Five days', json.loads(sent.data)['messages'][1]['content'])

    def test_missing_key_is_an_error(self):
        with patch.dict('os.environ', {'SALESINTEL_AI_PROVIDER': 'groq'}, clear=True):
            with self.assertRaises(ValueError): answer_from_sources('Hello', [])

if __name__ == '__main__': unittest.main()
