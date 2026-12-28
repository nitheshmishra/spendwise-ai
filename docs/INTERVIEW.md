# Resume and evaluator walkthrough

## Resume project entry (after testing and deploying)
**SpendWise AI — Full-stack personal finance tracker** | GitHub: [your repository] | Live: [your Vercel URL]
- Built and deployed a responsive React/TypeScript dashboard with FastAPI REST endpoints and PostgreSQL persistence for transactions, budgets and savings goals.
- Implemented JWT-based authentication, salted password hashing, account-scoped CRUD, CSV validation/import/export and INR financial visualizations using Recharts.
- Integrated configurable Gemini API analysis of monthly aggregates with a deterministic local fallback; added API and calculation tests and GitHub Actions CI.

Use "built with AI assistance" if asked. Do not claim production certification, live deployment, real bank integrations, AI use without configuring it, or working cloud services before verifying them.

## 60-second introduction
SpendWise is a personal finance management application. The frontend is built with React and TypeScript, using Vite for development and Tailwind CSS utilities plus custom CSS for the design. I use FastAPI in Python for the backend REST API. SQLAlchemy handles database access, with PostgreSQL on Neon for deployment. The application records transactions in rupees, tracks monthly budgets and savings goals, and visualizes expenses with Recharts. Users log in using JWT authentication, and each record is linked to their own account. Gemini can analyze monthly aggregate spending; the app also generates a local summary without an API key. I tested the API and calculation functions and configured CI.

## Live demo order (5 minutes)
1. Register fictional account and load demo data.
2. Show dashboard and month selector; explain net cash flow, not bank balance.
3. Create and edit a transaction; show totals and category chart change.
4. Add category budget and show progress.
5. Update a savings goal.
6. Export and import sample CSV.
7. Analyze month; point out source label and minimal-data API design.
8. Open Swagger docs, show repository structure and tests. Show deployment only after doing it.

## How the code flows
- frontend/src/main.tsx: React components, form state, sidebar, chart and table rendering, login and editor dialogs. React state controls rerenders.
- frontend/src/api.ts: fetch wrapper adds Authorization Bearer JWT, JSON, error handling; CSV download uses a Blob.
- frontend/src/finance.ts: pure calculation helpers; converts amounts to paise when summing to avoid floating-point accumulation.
- backend/main.py: FastAPI, Pydantic validation, SQLAlchemy ORM models, database sessions, auth dependencies, CRUD, demo, import/export, Gemini request.
- backend/tests/test_api.py: actual requests via TestClient and isolated SQLite database; exercises unauthorized access and Gemini mocked calls.
- frontend/src/finance.test.ts: Vitest tests financial calculation helpers.
- PostgreSQL tables: users, transactions, budgets, goals. Finance records use user_id foreign key. Budget uniqueness covers user, month and category.
- On sign-in: hash comparison → JWT signed with server secret → React saves token in sessionStorage → API sends bearer header → backend verifies signature, issuer and expiry → reads corresponding user → applies user ID filter to DB queries.
- On transaction creation: form → JSON REST POST → validation → rupees converted to integer paise → SQLAlchemy INSERT and commit → JSON response → frontend reloads data → charts recalculate.
- On AI request: backend filters current user's monthly transactions and computes aggregates → optional Gemini HTTP request → parses text; if missing key/error/limit, returns local summary with source label.

## Questions and answers
1. **Why React instead of plain HTML?** Components reuse UI and state changes update the dashboard without manually modifying DOM elements.
2. **Why TypeScript instead of JavaScript?** Static type checking catches mismatched shapes, such as a missing transaction amount, before deployment. It compiles to JavaScript.
3. **Why Vite?** Fast local development and optimized production assets; frontend does not need server-side rendering.
4. **Why Tailwind?** Utility classes help with consistent spacing and layouts; custom CSS handles themes and design tokens.
5. **Why FastAPI rather than Flask?** FastAPI provides validation through Pydantic, typing, automatic OpenAPI docs and straightforward API development. Flask is also viable.
6. **Why PostgreSQL rather than MongoDB?** Finance records have clear account relationships, constraints and transactional operations. SQL suits these structured data models.
7. **Why SQLAlchemy?** ORM maps Python classes to database tables and allows parameterized database queries; same application supports SQLite development and PostgreSQL deployment.
8. **What is REST?** An HTTP resource-oriented API. GET reads, POST creates, PUT updates, DELETE removes.
9. **How does authentication work?** Login validates a salted scrypt hash. Backend issues a signed two-hour JWT. Protected routes verify it and resolve the user.
10. **JWT vs encryption?** JWT payload is encoded and signed, not encrypted by default. It contains a user ID, times and issuer, not a password.
11. **How do you prevent accessing another user's data?** Filter every finance record by current user's ID, including updates and deletes. Tests check cross-user access.
12. **Why integer paise?** Monetary math must preserve two decimal places. Storing integer paise avoids floating-point database rounding.
13. **What does CORS do?** It tells browsers which origins are allowed to access the backend; it does not replace authentication.
14. **Why store keys in backend?** Vite environment variables are embedded in public JavaScript. Gemini/DB/JWT secrets must remain server-side.
15. **What if Gemini fails?** The backend returns a deterministic aggregate summary, labeled Local, with warning if configured provider failed.
16. **What data does AI receive?** Month, income, expenses and totals by predefined category. Not email, name or transaction notes.
17. **How do you test CSV?** Validate every row before committing the batch. Reject invalid/oversized CSV. Escape potentially executable spreadsheet notes on export.
18. **How does CI work?** GitHub Actions installs backend/FE dependencies, runs pytest/Vitest and builds Vite on pushes and PRs.
19. **How do you deploy?** GitHub repository, Neon database, Render API, Vercel frontend; configure backend secrets/CORS and frontend API URL.
20. **What improvements are needed for production?** Database migrations/backups, distributed rate limits, refresh/revocable tokens or secure cookies, CSP, email verification/reset, audit logs, security review and data deletion. Current app is an MVP.
21. **What if server restarts?** PostgreSQL data remains persistent. Locally SQLite persists in its file; cloud deployment forbids SQLite.
22. **Why are goals separate from expenses?** Goal progress is manually recorded; the app doesn't automatically transfer funds or track actual bank balances.
