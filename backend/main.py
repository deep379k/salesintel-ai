"""Application setup; feature endpoints live in the routes package."""
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import os
from pathlib import Path
from fastapi.staticfiles import StaticFiles

from authentication.security import current_user
from database.schema import lifespan
from routes import auth, leads, customers, followups, transactions, campaigns, assistant, lead_scoring, ai_analysis, lead_generation, automation, integrations

ORIGINS = [origin.strip() for origin in os.environ.get('SALESINTEL_ALLOWED_ORIGINS', 'http://localhost:5180,http://127.0.0.1:5180,http://localhost:5173,http://127.0.0.1:5173').split(',') if origin.strip()]
if os.environ.get('RENDER_EXTERNAL_URL'):
    ORIGINS.append(os.environ['RENDER_EXTERNAL_URL'].rstrip('/'))
READ_ONLY_POSTS = {'/api/knowledge/search', '/api/assistant/ask', '/api/assistant/workspace-question', '/api/assistant/workspace-text-question', '/api/ai/text-analysis'}
app = FastAPI(title="SalesIntel API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=ORIGINS, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.middleware('http')
async def protect_api(request: Request, call_next):
    if request.method == 'OPTIONS':
        return await call_next(request)
    if request.url.path.startswith('/api/'):
        origin = request.headers.get('origin')
        if request.method not in ('GET', 'HEAD') and origin not in ORIGINS:
            return JSONResponse({'detail':'Invalid request origin'}, status_code=403)
        public_auth = request.url.path in ('/api/auth/status', '/api/auth/setup', '/api/auth/login', '/api/auth/register')
        public_read = (request.method in ('GET', 'HEAD') and not request.url.path.startswith(('/api/integrations', '/api/auth/admin'))) or (request.method == 'POST' and request.url.path in READ_ONLY_POSTS)
        if not (public_auth or public_read):
            user = current_user(request)
            if not user:
                return JSONResponse({'detail':'Sign in required'}, status_code=401)
            admin_only = request.url.path.startswith(('/api/integrations', '/api/auth/admin'))
            if user['role'] not in ('admin', 'viewer') or (admin_only and user['role'] != 'admin'):
                return JSONResponse({'detail':'Administrator access required'}, status_code=403)
    return await call_next(request)


for router in (auth.router, leads.router, customers.router, followups.router, transactions.router, campaigns.router, assistant.router, lead_scoring.router, ai_analysis.router, lead_generation.router, automation.router, integrations.router):
    app.include_router(router)

@app.get('/health')
def health():
    return {'status': 'ok'}

frontend_dist = Path(__file__).resolve().parent.parent / 'frontend' / 'dist'
if frontend_dist.is_dir():
    app.mount('/', StaticFiles(directory=frontend_dist, html=True), name='frontend')
