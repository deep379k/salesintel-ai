from datetime import datetime, timezone
from fastapi import HTTPException


def list_candidates(db):
    return [dict(row) for row in db.execute("""SELECT c.id, c.name, c.company, c.email FROM customers c
        WHERE NOT EXISTS (SELECT 1 FROM leads l WHERE l.customer_id = c.id
            OR (trim(c.email) <> '' AND lower(trim(l.email)) = lower(trim(c.email))))
        ORDER BY c.name COLLATE NOCASE, c.id""").fetchall()]


def create_from_customer(db, customer_id):
    db.execute('BEGIN IMMEDIATE')
    customer = db.execute('SELECT * FROM customers WHERE id = ?', (customer_id,)).fetchone()
    if not customer:
        raise HTTPException(status_code=404, detail='Customer no longer exists.')
    duplicate = db.execute("""SELECT 1 FROM leads WHERE customer_id = ?
        OR (trim(?) <> '' AND lower(trim(email)) = lower(trim(?))) LIMIT 1""",
        (customer_id, customer['email'], customer['email'])).fetchone()
    if duplicate:
        raise HTTPException(status_code=409, detail='A linked lead or a lead with this email already exists.')
    cursor = db.execute("INSERT INTO leads (name, company, email, status, value, created_at, customer_id) VALUES (?, ?, ?, 'New', 0, ?, ?)",
        (customer['name'], customer['company'], customer['email'], datetime.now(timezone.utc).isoformat(), customer_id))
    return {'id': cursor.lastrowid, 'customer_id': customer_id}
