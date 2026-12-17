from fastapi import APIRouter, HTTPException
from database.connection import connection
from schemas.ai_analysis import TextAnalysis
from ai_engine.nlp.sentiment import analyze_sentiment
from ai_engine.nlp.intent_detection import detect_intent
from ai_engine.nlp.entity_extraction import extract_entities
from ai_engine.ml.sales_forecasting import forecast_monthly
from ai_engine.ml.churn_prediction import predict_churn
from ai_engine.ml.segmentation import segment_leads
from ai_engine.ml.anomaly_detection import detect_anomalies

router = APIRouter()


@router.post('/api/ai/text-analysis')
def text_analysis(payload: TextAnalysis):
    if not payload.text.strip():
        raise HTTPException(status_code=422, detail='Enter text to analyze.')
    return {'sentiment': analyze_sentiment(payload.text), 'intent': detect_intent(payload.text), 'entities': extract_entities(payload.text)}


@router.get('/api/ai/analytics')
def ai_analytics():
    with connection() as db:
        sales = [dict(row) for row in db.execute("SELECT amount, transaction_date FROM transactions WHERE kind='Sale'")]
        transactions = [row['amount'] for row in db.execute('SELECT amount FROM transactions')]
        leads = [dict(row) for row in db.execute('SELECT status FROM leads')]
    return {'forecast': forecast_monthly(sales), 'churn': predict_churn(),
            'segments': segment_leads(leads), 'anomalies': detect_anomalies(transactions)}
