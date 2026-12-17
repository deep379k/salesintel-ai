import hashlib
import time
from fastapi import Request
from database.connection import connection

def password_hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000).hex()

def current_user(request: Request):
    token = request.cookies.get('salesintel_session', '')
    if not token:
        return None
    with connection() as db:
        return db.execute('SELECT u.id, u.username, u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?', (hashlib.sha256(token.encode()).hexdigest(), int(time.time()))).fetchone()

