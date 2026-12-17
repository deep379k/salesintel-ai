import sqlite3
import unittest
from datetime import date
from io import BytesIO
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from ai_engine.ml.lead_scoring import score_lead
from ai_engine.ml.sales_forecasting import forecast_monthly
from routes.assistant import extract_pdf_text, assistant_workspace_text_question
from schemas.assistant import WorkspaceTextQuestion

class AIImprovementsTest(unittest.TestCase):
    def test_pdf_extracts_text_and_rejects_empty(self):
        writer = PdfWriter()
        page = writer.add_blank_page(width=300, height=300)
        font = writer._add_object(DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')}))
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        stream = DecodedStreamObject(); stream.set_data(b'BT /F1 12 Tf 20 100 Td (Sales policy example) Tj ET')
        page[NameObject('/Contents')] = writer._add_object(stream)
        output = BytesIO(); writer.write(output)
        self.assertIn('Sales policy example', extract_pdf_text(output.getvalue()))
        blank = PdfWriter(); blank.add_blank_page(width=100, height=100); output = BytesIO(); blank.write(output)
        with self.assertRaisesRegex(ValueError, 'No text found'): extract_pdf_text(output.getvalue())
        with self.assertRaises(ValueError): extract_pdf_text(b'not a pdf')

    def test_lead_suggestions_reflect_missing_details(self):
        lead = {'id': 1, 'name': 'Example', 'company': '', 'email': '', 'status': 'New', 'customer_id': None}
        self.assertEqual(len(score_lead(lead)['suggestions']), 4)
        lead.update(company='Example Co', email='a@example.com', status='Qualified', customer_id=1)
        self.assertEqual(score_lead(lead)['suggestions'], [])

    def test_forecast_exposes_actual_history_range(self):
        rows = [{'transaction_date': f'2026-0{month}-01', 'amount': month * 100} for month in (1, 2, 3)]
        result = forecast_monthly(rows, date(2026, 4, 1))
        self.assertEqual((result['forecast'], result['recent_min'], result['recent_max']), (200, 100, 300))

    def test_workspace_followup_filter_supports_iso_timestamp(self):
        db = sqlite3.connect(':memory:'); db.row_factory = sqlite3.Row
        db.execute('CREATE TABLE follow_ups (status TEXT, due_at TEXT)')
        db.execute("INSERT INTO follow_ups VALUES ('Pending', '2026-03-01T12:00:00+00:00')")
        with patch('routes.assistant.connection', return_value=db):
            result = assistant_workspace_text_question(WorkspaceTextQuestion(question='pending followups', start_date=date(2026, 3, 1), end_date=date(2026, 3, 1)))
        self.assertEqual(result['answer']['value'], 1)
        db.close()

if __name__ == '__main__': unittest.main()
