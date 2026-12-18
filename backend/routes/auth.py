from fastapi import APIRouter, HTTPException
from typing import Literal
from datetime import date, datetime, timezone
from database.connection import connection

from fastapi import Request, Response
import hashlib
import hmac
import secrets
import time
import os
from authentication.security import current_user, password_hash
from integrations import google_oauth

from schemas.auth import Credentials

router = APIRouter()

@router.post('/api/auth/register', status_code=201)
def register(credentials: Credentials):
    username = credentials.username.strip().lower()
    if len(username) < 3:
        raise HTTPException(status_code=422, detail='Username must be at least 3 characters')
    salt = secrets.token_hex(16)
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM users WHERE username=?', (username,)).fetchone() or db.execute('SELECT 1 FROM registration_requests WHERE username=?', (username,)).fetchone():
            raise HTTPException(status_code=409, detail='Username is already in use or awaiting approval')
        db.execute('INSERT INTO registration_requests (username, salt, password_hash) VALUES (?, ?, ?)', (username, salt, password_hash(credentials.password, salt)))
    return {'message': 'Registration submitted for administrator approval.'}

@router.get('/api/auth/admin/requests')
def registration_requests():
    with connection() as db:
        return [dict(row) for row in db.execute('SELECT id, username FROM registration_requests ORDER BY id').fetchall()]

@router.post('/api/auth/admin/requests/{request_id}/approve')
def approve_registration(request_id: int):
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM registration_requests WHERE id=?', (request_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail='Request not found')
        if db.execute('SELECT 1 FROM users WHERE username=?', (row['username'],)).fetchone():
            raise HTTPException(status_code=409, detail='Username is already in use')
        db.execute('INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, ?)', (row['username'], row['salt'], row['password_hash'], 'viewer'))
        db.execute('DELETE FROM registration_requests WHERE id=?', (request_id,))
    return {'message': 'Viewer approved.'}

@router.delete('/api/auth/admin/requests/{request_id}', status_code=204)
def reject_registration(request_id: int):
    with connection() as db:
        if not db.execute('DELETE FROM registration_requests WHERE id=?', (request_id,)).rowcount:
            raise HTTPException(status_code=404, detail='Request not found')


@router.get('/api/auth/status')
def auth_status(request: Request):
    with connection() as db:
        configured = bool(db.execute('SELECT 1 FROM users LIMIT 1').fetchone())
    user = current_user(request)
    return {'configured': configured, 'user': dict(user) if user else None}

@router.post('/api/auth/setup', status_code=201)
def setup(credentials: Credentials):
    if os.environ.get('SALESINTEL_DISABLE_SETUP', '').lower() == 'true':
        raise HTTPException(status_code=403, detail='Administrator setup is disabled')
    username = credentials.username.strip().lower()
    if len(username) < 3:
        raise HTTPException(status_code=422, detail='Username must be at least 3 characters')
    salt = secrets.token_hex(16)
    with connection() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT 1 FROM users LIMIT 1').fetchone():
            raise HTTPException(status_code=403, detail='Account setup is already complete')
        db.execute('INSERT INTO users (username, salt, password_hash, role) VALUES (?, ?, ?, ?)', (username, salt, password_hash(credentials.password, salt), 'admin'))
    return {'message':'Account created. Please sign in.'}

@router.post('/api/auth/login')
def login(credentials: Credentials, response: Response):
    with connection() as db:
        user = db.execute('SELECT * FROM users WHERE username=?', (credentials.username.strip().lower(),)).fetchone()
        if not user or not hmac.compare_digest(user['password_hash'], password_hash(credentials.password, user['salt'])):
            raise HTTPException(status_code=401, detail='Invalid username or password')
        token = secrets.token_urlsafe(32)
        expires = int(time.time()) + 8 * 60 * 60
        db.execute('DELETE FROM sessions WHERE expires_at <= ?', (int(time.time()),))
        db.execute('INSERT INTO sessions VALUES (?, ?, ?)', (hashlib.sha256(token.encode()).hexdigest(), user['id'], expires))
    response.set_cookie('salesintel_session', token, httponly=True, secure=os.environ.get('SALESINTEL_SECURE_COOKIES', '').lower() == 'true', samesite='lax', max_age=8*60*60, path='/')
    return {'username':user['username'], 'role':user['role']}

@router.post('/api/auth/logout')
def logout(request: Request, response: Response):
    token = request.cookies.get('salesintel_session', '')
    with connection() as db:
        db.execute('DELETE FROM sessions WHERE token_hash=?', (hashlib.sha256(token.encode()).hexdigest(),))
    google_oauth.disconnect()
    response.delete_cookie('salesintel_session', path='/')
    return {'message':'Signed out'}

