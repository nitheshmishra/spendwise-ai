# SpendWise AI

A personal finance tracking portfolio application for manually recording INR transactions, planning monthly category budgets, tracking savings goals and generating spending observations.

**Stack:** React · TypeScript · Vite · Tailwind CSS · Recharts · FastAPI · Python · SQLAlchemy · PostgreSQL · JWT · Gemini REST API.

## Features
- Account creation, login, two-hour bearer JWT, salted scrypt password hashes.
- Account-scoped transaction, budget and savings goal CRUD.
- Monthly income, expenses, net cash flow, rolling six-month chart and category breakdown.
- CSV import (validated as a batch; 500 rows max) and export; sample data for empty accounts.
- Responsive theme-switchable dashboard, with local insights if Gemini is not configured or fails.
- Local SQLite for onboarding; production requires PostgreSQL.
- CI workflow, API tests, TypeScript tests and deployment configuration.

## Quick start
Follow [Windows setup and deployment](docs/SETUP_AND_DEPLOY.md) from top to bottom. No Gemini key or cloud database is required to run locally.

## Architecture
```
Browser (React/Vite on Vercel)
  | HTTPS JSON + Authorization: Bearer <JWT>
FastAPI (Render)
  | SQLAlchemy ORM + psycopg
PostgreSQL (Neon)
  |
  +-- API optionally sends monthly aggregates to Gemini over HTTPS
```
The AI request is made by FastAPI, not by the browser. The browser calls the API and renders results. Database tables are users, transactions, budgets, goals. Each finance record belongs to a user; all finance queries filter by authenticated user ID. Amounts are stored as integer paise. No bank integration; values reflect manual records only. Savings goal entries are independent from transaction balance.

## Repository layout
- `frontend/`: Vite project, responsive UI, API client, calculation helpers and tests.
- `backend/`: FastAPI routes, ORM models, auth, CSV and AI integration.
- `docs/`: detailed setup, testing checklist, interview walkthrough and resume bullets.
- `render.yaml`: optional Render Blueprint. Manual deployment in the guide is recommended.
- `.github/workflows/ci.yml`: runs frontend/backend checks on commits.
- `frontend/vercel.json`: frontend build configuration.

## Tests
Backend: from backend, install requirements-dev.txt and run `python -m pytest -q`.
Frontend: from frontend, run `npm ci`, `npm test`, and `npm run build`.

API reference at local backend `http://127.0.0.1:8000/docs`. Health: `/health`.

## Privacy and security limitations
Use fictional data in a public portfolio demo. No bank accounts are connected. AI is opt-in via Analyze and sends only category-level aggregates and totals, never names/emails/notes. Review the Google API data-use terms and quota before enabling it. Local fallback is not AI-generated. The app is a portfolio MVP, not a production-certified financial service: sessionStorage tokens are accessible to scripts; use a strong CSP, dependency monitoring, refresh-token rotation/revocation, distributed rate limiting, email verification/password resets, backups, retention/deletion tools, DB migrations and a security review before handling sensitive production data. Current request limits are per process (auth 20/min per client, Gemini 4/min per account and 20/min globally), not distributed. Log out clears the browser token; a copied JWT remains valid until expiration.

## Documentation
- [Setup and deployment](docs/SETUP_AND_DEPLOY.md)
- [Feature checklist](docs/TEST_CHECKLIST.md)
- [Resume and interview prep](docs/INTERVIEW.md)
- [Verification report](docs/VERIFICATION.md)
