# SalesIntel AI

SalesIntel AI is a local-first sales workspace for managing leads, customers, follow-ups, transactions, campaigns, and business notes. Its dashboard brings saved records together, and an optional local AI assistant answers questions from knowledge-base excerpts.

> **Status:** Prototype for local use. Production security and deployment configuration are not complete. Do not expose it to an untrusted network yet.

## Features

- Lead and customer records, sales pipeline, follow-up queue, and optional in-app reminders.
- Recorded sales and expenses, simple reports, and an overview of the workspace.
- Explainable rule-based lead readiness and a three-month sales baseline; these are not trained predictions.
- Knowledge notes, text and PDF import, and a local Ollama assistant with source excerpts.
- Optional HubSpot contact preview/import and Gmail draft creation. Campaign records do not send messages.
- Guests can view workspace data and use read-only AI features. Administrator-approved accounts can modify workspace records; administrators manage account approvals and integrations.

### What the workspace provides

| Area | What you can do |
| --- | --- |
| Overview | Review lead counts, pipeline stages, recorded sales and expenses, and basic insights. |
| Leads and customers | Add, edit, search, and organize records; track leads through sales stages. |
| Follow-ups | Schedule follow-ups and review overdue items, upcoming work, and open leads without a pending follow-up. |
| Sales and reports | Record sales and expenses, review the pipeline, and generate summaries from saved data. |
| AI assistant | Ask about saved knowledge notes or choose supported questions about workspace totals. |
| Knowledge base | Maintain notes and import UTF-8 text or extract selectable text from PDFs. |
| Analysis | Review rule-based lead scores, a simple sales baseline, text analysis, and transaction outlier indications. |
| Campaigns and integrations | Plan campaigns, preview and import HubSpot contacts, and create Gmail drafts for review. |

The results depend on the records entered. The application does not automatically send customer messages or provide accounting, trained predictions, or guaranteed AI answers.

## Screenshots

The screenshots below show example data from a demonstration workspace.

### Overview

![SalesIntel AI overview with lead and pipeline metrics](docs/screenshots/overview.png)

### Sales pipeline

![Sales pipeline organized by opportunity stage](docs/screenshots/sales-pipeline.png)

### Sales and expenses

![Recorded sales and expenses with example transactions](docs/screenshots/sales-expenses.png)

### AI assistant

![AI assistant for knowledge-base and workspace questions](docs/screenshots/ai-assistant.png)

## Requirements

- Python 3.13 and Node.js with npm.
- SQLite is the default database. MySQL 8 is supported when explicitly configured.
- Optional: Ollama running locally with the `llama3.2:3b` model for generated answers.

## Run locally on Windows

From PowerShell in the project folder, install the dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend
npm install
cd ..
```

Start the backend with SQLite:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

Or, for an existing local MySQL database initialized with `backend/database/mysql_schema.sql`, run `powershell -ExecutionPolicy Bypass -File .\start-mysql.ps1` and enter the MySQL username and password at the prompts. The script uses the `salesintel_ai` database; it does not migrate SQLite data.

In a second PowerShell window, start the frontend:

```powershell
cd frontend
npm run dev -- --host 127.0.0.1 --port 5180 --strictPort
```

Open http://localhost:5180. Set up an administrator account before relying on access controls. Keep both windows open; press Ctrl+C in each to stop. The default SQLite database is `backend/salesintel.db`. Back up the database before moving or deleting it.

## AI and automation

The assistant uses Ollama at `127.0.0.1:11434` and retrieves saved notes through TF-IDF keyword matching. It may miss relevant material or generate incorrect answers; check the sources. PDF imports extract selectable text, up to 5 MB, 100 pages, and 50,000 characters. Scanned PDFs require OCR first; encrypted PDFs are not supported.

For an optional hosted model, set `SALESINTEL_AI_PROVIDER=groq` and provide `GROQ_API_KEY` as a backend secret. The default model is `openai/gpt-oss-20b` and can be changed using `SALESINTEL_AI_MODEL`. Questions and retrieved excerpts are sent to Groq when this option is used. Free-tier availability and limits depend on the provider and account; never place the API key in frontend code or commit it.

Follow-up reminders are in-app only, disabled by default, and require the backend to be running. No automatic email or customer messages are sent. Forecasts require sales in each of the last three completed months and are simple historical averages. Currency is not configured.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-test.txt
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests
cd ..\frontend
npm run build
```

`backend/tests/mysql_journey_check.py` is a separate integration check for a locally configured MySQL administrative login path named `salesintel`. It creates and removes a temporary test database and account; it also calls the local Ollama model.

## Structure

```text
backend/   FastAPI routes, database access, AI features, and tests
frontend/  React and Vite user interface
```

## Privacy and security

Guests can currently read saved leads, customers, transactions, and knowledge notes. Use only information appropriate for that audience. Never commit passwords, API keys, OAuth tokens, database files, or real customer exports. `.gitignore` excludes common local data and configuration files but is not a substitute for reviewing changes before publishing.

Sessions and authentication are designed for a local prototype. HTTPS-only cookies, login abuse protection, production configuration, secret management, backups, and deployment review remain necessary. The initial administrator must be configured before public exposure. The local Ollama and MySQL addresses will not work automatically on a hosted service.

### Passwords and access

- Create the administrator account through the application on first setup. Passwords must contain at least 12 characters; choose a unique, strong password and store it in a password manager. Password recovery is not implemented.
- The app stores salted password hashes rather than plaintext account passwords. Approved users can add, edit, and delete workspace records, so approve requests only from people you trust.
- Guests can view workspace records and ask the AI assistant questions without signing in. Do not enter confidential business data while the app is configured for public viewing.
- Enter MySQL credentials at the startup prompt. Do not put passwords or tokens in source files, screenshots, issue reports, or this README. Rotate any credential that has been exposed.
- Keep the local database and backups private. Review the files you intend to publish; ignored files can still be shared accidentally outside Git.

## Integrations

HubSpot uses `HUBSPOT_ACCESS_TOKEN` with contact-read permission. Gmail draft creation can use `GMAIL_ACCESS_TOKEN`, or Google OAuth credentials (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and optionally `GOOGLE_REFRESH_TOKEN`). The local OAuth callback is `http://localhost:8000/api/integrations/gmail/callback`. Configure credentials privately in the backend environment; never put them in this repository. The local OAuth connection is held in backend memory and is cleared on sign-out or restart.

WhatsApp, Zoho, autonomous agents, trained predictive models, password recovery, and outgoing automated notifications are not implemented.
