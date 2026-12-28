# SpendWise — Setup and deployment (Windows PowerShell)

You do NOT need to code from scratch. First get it working on your laptop, then publish it on GitHub and deploy it. Each block below shows commands to paste; do not paste the surrounding explanation. Example URLs/usernames must be replaced with YOUR actual values.

## 1. Prerequisites
Install Git (https://git-scm.com/download/win), Node.js 22 LTS (https://nodejs.org/en/download), Python 3.12 (https://www.python.org/downloads/) and VS Code. Choose Add Python to PATH if offered. Restart VS Code after installation.

Open PowerShell and verify:
```powershell
node -v
npm -v
py -3.12 --version
git --version
```
If PowerShell blocks npm.ps1, use `npm.cmd` in place of `npm` throughout. We explicitly call the virtual environment Python without activating it, so no execution policy changes are required.

## 2. Extract and open
Right-click the ZIP → Extract All → choose a folder such as Downloads\SpendWise. In the extracted folder, you should see README.md, backend, frontend, docs and render.yaml directly. Open this folder in VS Code (File → Open Folder). Open Terminal → New Terminal. Confirm:
```powershell
Get-ChildItem -Force
```
If backend and frontend are not listed, navigate to the directory that actually contains them.

## 3. Backend local setup (Terminal 1)
```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```
Copy the generated 64-character secret. In VS Code open **backend/.env** (not .env.example) and edit the following lines:
```dotenv
APP_ENV=development
DATABASE_URL=sqlite:///./spendwise.db
JWT_SECRET=PASTE_YOUR_GENERATED_SECRET_HERE
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.5-flash
```
Replace JWT_SECRET entirely, without extra spaces. DATABASE_URL is a local SQLite file created automatically. You can leave GEMINI_API_KEY empty; the app uses local analysis.

### Optional Gemini key
Visit https://aistudio.google.com/apikey and create or select an API key. Paste it after GEMINI_API_KEY= inside **backend/.env**, never inside frontend files, GitHub or a chat message. If the default model is unavailable, select a generateContent-compatible model that your Google AI Studio project actually supports; use the model ID alone, not a full URL. Check usage limits, data policies and charges before enabling it. Restart backend after changes.

Start the server:
```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```
Keep Terminal 1 open. In a browser visit http://127.0.0.1:8000/health; expected JSON: {"status":"ok"}. Visit http://127.0.0.1:8000/docs to see Swagger API docs. Opening just / returns 404; that is expected.

## 4. Frontend local setup (Terminal 2)
Open a second VS Code terminal from the project root (or cd .. if it opens in backend).
```powershell
cd frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```
The file **frontend/.env.local** should contain only:
```dotenv
VITE_API_URL=http://127.0.0.1:8000
```
Go to http://localhost:5173. If Vite chooses another port, stop it and free 5173, or add the new exact origin to backend CORS_ORIGINS and restart backend.

## 5. Test locally
Click Create account, enter a fictional name/email and a password of at least 8 characters. No verification email is sent. Sign in. Click Load demo data once in an empty account. Check dashboard, add/edit/delete transaction, create budget for the currently selected month, create goal, update savings, open AI insights and Analyze this month. If no Gemini key, you should see Local spending summary. With a supported key, expect Gemini-generated; otherwise read fallback warning. Change theme and resize window. Sign out and log in again. Use docs/TEST_CHECKLIST.md for complete steps and CSV sample.
Run automated tests in new terminals:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -q
```
```powershell
cd frontend
npm test
npm run build
```
The latter creates dist/ and checks TypeScript.

## 6. Push to GitHub
Create a GitHub account if needed. Go to https://github.com/new and create an empty repository called spendwise-ai; do not initialize with README or license. Public is fine for a portfolio once secrets are excluded. In a new terminal at extracted root:
```powershell
git init
git add .
git status --short
```
Confirm that backend/.env, frontend/.env.local, .venv, node_modules, local database and dist are NOT staged. The provided .gitignore covers these. .env.example files SHOULD be staged.
```powershell
git commit -m "Build SpendWise personal finance tracker"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/spendwise-ai.git
git push -u origin main
```
Replace YOUR_USERNAME. If Git asks for identity, set it with `git config --global user.name "Your Name"` and `git config --global user.email "your GitHub email"`. Follow Git Credential Manager browser sign-in prompt. Never paste API keys into a Git commit. If a secret accidentally reaches a remote, revoke/rotate it immediately and remove it from history.

## 7. Neon PostgreSQL
Visit https://neon.com/ and sign up. Create a project named spendwise and database (default is commonly neondb). Open Connect / connection details. Copy the PostgreSQL URI, preferably the pooled URI for cloud deployment. It resembles:
```text
postgresql://USER:PASSWORD@YOUR_HOST/neondb?sslmode=require
```
Use the FULL copied URI, including SSL options. Do not share it; it contains a database password. The backend converts postgres:// or postgresql:// to SQLAlchemy's postgresql+psycopg:// automatically. No manual table creation is needed; the app creates tables on startup.
Optional: test Neon locally by replacing backend/.env DATABASE_URL with your copied URI, restart backend and register again. Local SQLite data will NOT transfer automatically. For public deployment always use a separate database and fictional test users. Check your Neon plan's current quotas/charges.

## 8. Render — deploy the Python backend
Go to https://dashboard.render.com and connect GitHub. Choose New → Web Service, select spendwise-ai repository and main branch. Fill:
- Name: spendwise-api (or unique name)
- Language/runtime: Python
- Root Directory: backend
- Build Command: pip install -r requirements.txt
- Start Command: uvicorn main:app --host 0.0.0.0 --port $PORT
- Instance: free if offered and suitable; review current pricing.
- Health check path: /health

In Render's Environment Variables section enter each KEY and VALUE separately (no surrounding quotes):
| Key | Value |
|---|---|
| APP_ENV | production |
| PYTHON_VERSION | 3.12.10 |
| DATABASE_URL | entire Neon PostgreSQL URI |
| JWT_SECRET | newly generated 64-character random secret from step 3 |
| CORS_ORIGINS | http://localhost:5173 (temporary; replace after Vercel) |
| GEMINI_API_KEY | your Google AI Studio API key, or leave unset |
| GEMINI_MODEL | gemini-2.5-flash or supported model ID |

Use a DIFFERENT secret from local. Render provides PORT automatically; do not set it manually.
Deploy and wait for logs to show startup complete. Copy your actual Render HTTPS URL (e.g. https://spendwise-api-abc.onrender.com). Open YOUR_URL/health and YOUR_URL/docs. Do not proceed before health succeeds. A sleeping free service may take time to wake. If the database connection fails, check exact Neon URI, TLS, credentials and database access. Render Blueprint render.yaml is an alternative to manual creation, not an additional required service.

## 9. Vercel — deploy React frontend
Visit https://vercel.com/new. Import the same GitHub repository. Select:
- Project Name: spendwise-ai (or available name)
- Framework Preset: Vite
- Root Directory: frontend (click Edit)
- Build Command: npm run build
- Output Directory: dist
- Install Command: npm ci (optional override; detected lockfile also works)
- Node.js: 22.x if available (or supported newer version)

Under Environment Variables add:
```text
VITE_API_URL = https://YOUR-REAL-RENDER-SERVICE.onrender.com
```
No trailing /api or /health; our code adds /api. Set for Production, and Preview only if you plan to authorize the preview origin. No database URL, JWT secret or Gemini key belongs in Vercel. VITE values are public browser configuration.
Deploy. Copy actual production URL, e.g. https://spendwise-ai-abc.vercel.app.

## 10. Connect the deployed frontend to the backend (important)
Return to Render → your service → Environment. Change:
```text
CORS_ORIGINS=https://YOUR-REAL-PRODUCTION-PROJECT.vercel.app,http://localhost:5173,http://127.0.0.1:5173
```
Replace first origin with the real Vercel URL, without trailing slash. If you want production-only access, remove localhost origins. Save/redeploy backend. Do not set * or add arbitrary preview origins. If VITE_API_URL changes, redeploy Vercel to rebuild browser assets.

## 11. Final live check
Open the production Vercel URL in an incognito/private browser. Register a new fictional account; it is independent from local SQLite. Load demo data. Test all features per checklist. Reload and verify records persist. Open a second account, confirm it sees no first account data. Ensure /health responds on Render. Use local data or disable Gemini if quota/model unavailable. Check Render logs and Neon dashboard for DB activity. The cloud deployment is not performed by this ZIP.

## 12. Update and troubleshoot
After code edits from root:
```powershell
git add .
git commit -m "Improve SpendWise"
git push
```
Render/Vercel normally rebuild if auto-deploy is enabled. Check deployments and redeploy manually if needed.
- Module not found: use correct folder and install dependencies.
- JWT_SECRET error: edit backend/.env and restart.
- Failed to fetch: confirm backend /health, correct frontend URL, exact CORS origin, and redeploy after changes.
- 401: session lasts two hours; sign in again.
- 409: duplicate account/category budget or demo data already present.
- AI fallback: missing key, model retired/unavailable, quota or upstream error. Configure a supported model and inspect Google AI Studio.
- Database change: new DB means new account/data. Keep backups; schema creation is for fresh DBs, not migrations.
- Public service: use sample data only, review service quotas and security limitations in README before real use.

## Official platform references
- Render FastAPI: https://render.com/docs/deploy-fastapi
- Render environment variables: https://render.com/docs/configure-environment-variables
- Neon secure connection: https://neon.com/docs/connect/connect-securely
- Vercel Vite: https://vercel.com/docs/frameworks/frontend/vite
- Vercel environment variables: https://vercel.com/docs/environment-variables
- Gemini API: https://ai.google.dev/gemini-api/docs
- GitHub remote repositories: https://docs.github.com/en/get-started/git-basics/managing-remote-repositories

Dashboards, availability, pricing and model IDs can change; check account-specific options before creating services.
