"""Run a disposable MySQL integration check using the configured mysql login path."""
import os
import secrets
import subprocess
from pathlib import Path
from unittest.mock import patch

import mysql.connector
from fastapi.testclient import TestClient
from main import app
from tests.test_user_journey import sample_pdf

MYSQL = r'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe'
suffix = secrets.token_hex(8)
database = 'salesintel_test_' + suffix
username = 'sit_' + suffix
password = secrets.token_hex(24)

def mysql_admin(sql):
    subprocess.run([MYSQL, '--login-path=salesintel'], input=sql, text=True, check=True, capture_output=True)

database_created = False
user_created = False
try:
    mysql_admin(f'CREATE DATABASE `{database}` CHARACTER SET utf8mb4;')
    database_created = True
    mysql_admin(f"CREATE USER '{username}'@'localhost' IDENTIFIED BY '{password}';")
    user_created = True
    mysql_admin(f"GRANT ALL PRIVILEGES ON `{database}`.* TO '{username}'@'localhost';")
    with mysql.connector.connect(host='127.0.0.1', user=username, password=password, database=database) as conn:
        with conn.cursor() as cursor:
            for statement in Path('database/mysql_schema.sql').read_text(encoding='utf-8').split(';'):
                if statement.strip(): cursor.execute(statement)
        conn.commit()
    settings = {'SALESINTEL_DB_ENGINE':'mysql', 'SALESINTEL_MYSQL_HOST':'127.0.0.1', 'SALESINTEL_MYSQL_DATABASE':database, 'SALESINTEL_MYSQL_USER':username, 'SALESINTEL_MYSQL_PASSWORD':password}
    with patch.dict(os.environ, settings), TestClient(app, headers={'Origin':'http://localhost:5180'}) as admin, TestClient(app, headers={'Origin':'http://localhost:5180'}) as viewer:
        def check(condition, name):
            if not condition: raise AssertionError(name)
            print('PASS:', name)
        admin_data = {'username':'admin', 'password':'test-admin-password'}
        user_data = {'username':'viewer', 'password':'test-viewer-password'}
        check(viewer.get('/api/leads').status_code == 200, 'guest can read leads')
        check(viewer.post('/api/leads', json={'name':'Demo','status':'New','value':50}).status_code == 401, 'guest cannot edit')
        check(admin.post('/api/auth/setup', json=admin_data).status_code == 201, 'admin setup')
        check(admin.post('/api/auth/login', json=admin_data).status_code == 200, 'admin login')
        check(viewer.post('/api/auth/register', json=user_data).status_code == 201, 'registration')
        check(viewer.post('/api/auth/login', json=user_data).status_code == 401, 'pending user blocked')
        requests = admin.get('/api/auth/admin/requests').json()
        check(len(requests) == 1, 'request visible to administrator')
        check(admin.post(f"/api/auth/admin/requests/{requests[0]['id']}/approve").status_code == 200, 'approval')
        check(viewer.post('/api/auth/login', json=user_data).json()['role'] == 'viewer', 'viewer login')
        check(viewer.get('/api/leads').status_code == 200, 'viewer can read private leads')
        check(viewer.post('/api/leads', json={'name':'Demo','status':'New','value':50}).status_code == 201, 'approved user can edit')
        check(admin.post('/api/leads', json={'name':'Demo','status':'New','value':50}).status_code == 201, 'admin adds lead')
        check(admin.get('/api/lead-scores').status_code == 200, 'lead scoring')
        check(admin.get('/api/ai/analytics').status_code == 200, 'analytics')
        pdf = admin.post('/api/knowledge/extract-pdf', content=sample_pdf(), headers={'Content-Type':'application/pdf'})
        check(pdf.status_code == 200 and 'five days' in pdf.json()['content'], 'PDF extraction')
        check(admin.post('/api/knowledge', json={'title':'Demo delivery', 'content':pdf.json()['content']}).status_code == 201, 'save PDF text')
        answer = viewer.post('/api/assistant/ask', json={'query':'How many days does delivery take?'})
        check(answer.status_code == 200 and bool(answer.json()['sources']) and bool(answer.json()['answer']), 'assistant answers with local model and source')
        check(viewer.post('/api/assistant/workspace-question', json={'metric':'leads'}).json()['value'] == 2, 'workspace answer')
finally:
    if user_created: mysql_admin(f"DROP USER '{username}'@'localhost';")
    if database_created: mysql_admin(f'DROP DATABASE `{database}`;')
