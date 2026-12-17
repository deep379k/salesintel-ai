import sqlite3
import unittest
from unittest.mock import patch

from ai_engine.ml.lead_scoring import score_lead
from routes.lead_scoring import list_lead_scores


class LeadScoringTest(unittest.TestCase):
    def test_score_explains_all_factors_and_excludes_closed(self):
        lead = {'id': 1, 'name': 'Example', 'company': 'Company', 'email': 'a@example.com', 'status': 'Qualified', 'customer_id': 1}
        result = score_lead(lead)
        self.assertEqual(result['score'], 100)
        self.assertEqual(sum(factor['points'] for factor in result['factors']), 100)
        self.assertIsNone(score_lead({**lead, 'status': 'Won'}))
        self.assertIsNone(score_lead({**lead, 'status': 'Lost'}))
        self.assertEqual(score_lead({**lead, 'status': 'New', 'company': '', 'email': ' ', 'customer_id': None})['score'], 20)

    def test_only_open_leads_sorted_by_score(self):
        db = sqlite3.connect(':memory:')
        db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE leads (id INTEGER, name TEXT, company TEXT, email TEXT, status TEXT, customer_id INTEGER)')
        db.executemany('INSERT INTO leads VALUES (?, ?, ?, ?, ?, ?)', [(1, 'New', '', '', 'New', None), (2, 'Qualified', '', '', 'Qualified', None), (3, 'Closed', '', '', 'Won', None)])
        with patch('routes.lead_scoring.connection', return_value=db):
            results = list_lead_scores()
            self.assertEqual([(item['id'], item['score']) for item in results], [(2, 60), (1, 20)])
        db.close()


if __name__ == '__main__':
    unittest.main()
