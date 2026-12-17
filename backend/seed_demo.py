"""Add clearly marked sample records to the local workspace once."""
from datetime import datetime, timedelta, timezone
from database.connection import connection

now = datetime.now(timezone.utc)
stamp = now.isoformat()
samples = [
    ('Demo - Maya Patel', 'Demo - Northstar Retail', 'maya@example.com', 'New', 18000),
    ('Demo - Alex Morgan', 'Demo - Cedar Labs', 'alex@example.com', 'Contacted', 32000),
    ('Demo - Priya Shah', 'Demo - Brightwave', 'priya@example.com', 'Qualified', 45000),
    ('Demo - Jordan Lee', 'Demo - Horizon Co', 'jordan@example.com', 'Qualified', 27000),
    ('Demo - Sam Rivera', 'Demo - Atlas Works', 'sam@example.com', 'Won', 38000),
    ('Demo - Aisha Khan', 'Demo - Willow Group', 'aisha@example.com', 'Won', 24000),
    ('Demo - Chris Chen', 'Demo - Bluebird Studio', 'chris@example.com', 'Lost', 12000),
    ('Demo - Elena Ross', 'Demo - Summit Goods', 'elena@example.com', 'New', 15000),
]

with connection() as db:
    if db.execute("SELECT 1 FROM knowledge_documents WHERE title = 'Demo - About this sample workspace'").fetchone():
        print('Demo records already exist; no changes made.')
    else:
        for index, (name, company, email, status, value) in enumerate(samples):
            customer_id = db.execute('INSERT INTO customers (name, company, email, phone, created_at) VALUES (?, ?, ?, ?, ?)', (name, company, email, '', stamp)).lastrowid
            lead_id = db.execute('INSERT INTO leads (name, company, email, status, value, created_at, customer_id) VALUES (?, ?, ?, ?, ?, ?, ?)', (name, company, email, status, value, stamp, customer_id)).lastrowid
            if index in (0, 1, 2):
                db.execute('INSERT INTO follow_ups (lead_id, due_at, note, status) VALUES (?, ?, ?, ?)', (lead_id, (now + timedelta(days=index + 2)).isoformat(), 'Demo - Review the opportunity and plan the next conversation.', 'Pending'))
        for kind, description, amount, days in [('Sale', 'Demo - Atlas Works project', 38000, 65), ('Sale', 'Demo - Willow Group project', 24000, 30), ('Expense', 'Demo - Marketing campaign', 6500, 25), ('Expense', 'Demo - Sales tools', 1800, 10)]:
            db.execute('INSERT INTO transactions (kind, description, amount, transaction_date) VALUES (?, ?, ?, ?)', (kind, description, amount, (now - timedelta(days=days)).date().isoformat()))
        db.execute('INSERT INTO campaigns (name, channel, status, start_date, notes, created_at) VALUES (?, ?, ?, ?, ?, ?)', ('Demo - Spring outreach', 'Email', 'Planned', (now + timedelta(days=7)).date().isoformat(), 'Demo - A sample campaign for planning outreach.', stamp))
        db.execute('INSERT INTO knowledge_documents (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)', ('Demo - About this sample workspace', 'Demo data illustrates how SalesIntel AI can track opportunities, follow-ups, campaigns and recorded transactions. These companies and amounts are fictional.', stamp, stamp))
        print('Added 8 demo leads and customers, 3 follow-ups, 4 transactions, 1 campaign and 1 knowledge note.')
