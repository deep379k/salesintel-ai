from fastapi import APIRouter, HTTPException
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection


from schemas.transactions import TransactionInput

router = APIRouter()


def validate_transaction(item: TransactionInput):
    from datetime import date
    try:
        date.fromisoformat(item.transaction_date)
    except ValueError:
        raise HTTPException(status_code=422, detail='Enter a valid date')
    if not item.description.strip():
        raise HTTPException(status_code=422, detail='Description is required')

@router.get('/api/transactions')
def list_transactions():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT * FROM transactions ORDER BY transaction_date DESC, id DESC').fetchall()]

@router.post('/api/transactions', status_code=201)
def create_transaction(item: TransactionInput):
    validate_transaction(item)
    with connection() as db:
        cursor = db.execute('INSERT INTO transactions (kind, description, amount, transaction_date) VALUES (?, ?, ?, ?)', (item.kind, item.description.strip(), item.amount, item.transaction_date))
        return dict(db.execute('SELECT * FROM transactions WHERE id=?', (cursor.lastrowid,)).fetchone())

@router.put('/api/transactions/{transaction_id}')
def update_transaction(transaction_id: int, item: TransactionInput):
    validate_transaction(item)
    with connection() as db:
        cursor = db.execute('UPDATE transactions SET kind=?, description=?, amount=?, transaction_date=? WHERE id=?', (item.kind, item.description.strip(), item.amount, item.transaction_date, transaction_id))
        if not cursor.rowcount:
            raise HTTPException(status_code=404, detail='Transaction not found')
        return dict(db.execute('SELECT * FROM transactions WHERE id=?', (transaction_id,)).fetchone())

@router.delete('/api/transactions/{transaction_id}', status_code=204)
def delete_transaction(transaction_id: int):
    with connection() as db:
        if not db.execute('DELETE FROM transactions WHERE id=?', (transaction_id,)).rowcount:
            raise HTTPException(status_code=404, detail='Transaction not found')

