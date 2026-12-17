import sqlite3
import unittest
from datetime import date
from unittest.mock import patch

from ai_engine.nlp.sentiment import analyze_sentiment
from ai_engine.nlp.intent_detection import detect_intent
from ai_engine.nlp.entity_extraction import extract_entities
from ai_engine.ml.sales_forecasting import forecast_monthly
from ai_engine.ml.churn_prediction import predict_churn
from ai_engine.ml.segmentation import segment_leads
from ai_engine.ml.anomaly_detection import detect_anomalies
from ai_engine.rag.text_splitter import split_text
from ai_engine.rag.rag_pipeline import search_notes
from routes.assistant import ask_assistant
from schemas.assistant import KnowledgeSearch


class LocalAITest(unittest.TestCase):
    def test_nlp_rules_and_ambiguous_intent(self):
        self.assertEqual(analyze_sentiment('This is not good')['label'], 'negative')
        self.assertEqual(analyze_sentiment('hello there')['label'], 'neutral')
        self.assertEqual(detect_intent('What is the price?')['intent'], 'pricing')
        self.assertEqual(detect_intent('cancel and refund the order')['intent'], 'unclear')
        self.assertEqual(extract_entities('Write to a@example.com on 2026-01-02')['emails'], ['a@example.com'])

    def test_forecast_requires_three_completed_months(self):
        today = date(2026, 1, 15)
        records = [{'transaction_date': '2025-10-05', 'amount': 100}, {'transaction_date': '2025-11-05', 'amount': 200}, {'transaction_date': '2025-12-05', 'amount': 300}, {'transaction_date': '2026-01-02', 'amount': 999}]
        result = forecast_monthly(records, today)
        self.assertEqual(result['forecast'], 200)
        self.assertEqual(result['target_month'], '2026-01')
        self.assertFalse(forecast_monthly(records[:2], today)['available'])

    def test_anomaly_and_unavailable_churn(self):
        self.assertFalse(predict_churn()['available'])
        self.assertFalse(detect_anomalies([1, 2])['available'])
        self.assertEqual(detect_anomalies([10, 10, 11, 11, 12, 12, 13, 100])['outlier_count'], 1)
        self.assertEqual(segment_leads([{'status': 'New'}, {'status': 'Won'}])[0]['count'], 1)

    def test_chunked_retrieval_reflects_edits_and_deletes(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE knowledge_documents (id INTEGER, title TEXT, content TEXT, updated_at TEXT)')
        db.execute('INSERT INTO knowledge_documents VALUES (1, ?, ?, ?)', ('Guide', 'filler ' * 200 + 'zebracorn support details', '2026-01-01'))
        self.assertGreater(len(split_text('x' * 1000)), 1)
        self.assertIn('zebracorn', search_notes(db, 'zebracorn')[0]['snippet'])
        db.execute('UPDATE knowledge_documents SET content=?', ('updated content',))
        self.assertEqual(search_notes(db, 'zebracorn'), [])
        db.execute('DELETE FROM knowledge_documents')
        self.assertEqual(search_notes(db, 'updated'), [])
        db.close()

    def test_answer_uses_sources_and_handles_no_match(self):
        source = {'id': 1, 'title': 'Guide', 'snippet': 'Return within 30 days', 'updated_at': '2026-01-01'}
        with patch('routes.assistant.search_knowledge', return_value={'results': [source]}), patch('routes.assistant.answer_from_sources', return_value='30 days [1]') as llm:
            result = ask_assistant(KnowledgeSearch(query='return policy'))
            self.assertEqual(result['answer'], '30 days [1]')
            self.assertEqual(result['sources'], [source])
            llm.assert_called_once()
        with patch('routes.assistant.search_knowledge', return_value={'results': []}), patch('routes.assistant.answer_from_sources') as llm:
            self.assertIsNone(ask_assistant(KnowledgeSearch(query='missing'))['answer'])
            llm.assert_not_called()


if __name__ == '__main__':
    unittest.main()
