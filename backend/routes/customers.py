from fastapi import APIRouter, HTTPException
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection


from schemas.customers import CustomerInput

router = APIRouter()


def clean_customer(customer: CustomerInput):
    data = {key: value.strip() for key, value in customer.model_dump().items()}
    if not data['name']:
        raise HTTPException(status_code=422, detail='Name is required')
    return data

@router.get('/api/customers')
def list_customers():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT * FROM customers ORDER BY id DESC').fetchall()]

@router.post('/api/customers', status_code=201)
def create_customer(customer: CustomerInput):
    data = clean_customer(customer)
    with connection() as db:
        cursor = db.execute('INSERT INTO customers (name, company, email, phone, created_at) VALUES (?, ?, ?, ?, ?)', (data['name'], data['company'], data['email'], data['phone'], datetime.now(timezone.utc).isoformat()))
        return dict(db.execute('SELECT * FROM customers WHERE id=?', (cursor.lastrowid,)).fetchone())

@router.put('/api/customers/{customer_id}')
def update_customer(customer_id: int, customer: CustomerInput):
    data = clean_customer(customer)
    with connection() as db:
        cursor = db.execute('UPDATE customers SET name=?, company=?, email=?, phone=? WHERE id=?', (data['name'], data['company'], data['email'], data['phone'], customer_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail='Customer not found')
        return dict(db.execute('SELECT * FROM customers WHERE id=?', (customer_id,)).fetchone())

@router.delete('/api/customers/{customer_id}', status_code=204)
def delete_customer(customer_id: int):
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM leads WHERE customer_id=? LIMIT 1', (customer_id,)).fetchone():
            raise HTTPException(status_code=409, detail='Unlink this customer from leads before deleting')
        if db.execute('DELETE FROM customers WHERE id=?', (customer_id,)).rowcount == 0:
            raise HTTPException(status_code=404, detail='Customer not found')

