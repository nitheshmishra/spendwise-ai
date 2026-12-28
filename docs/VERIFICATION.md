# Verification report

Build was checked on 25 December 2026 using Python 3.12, Node 24 and a local SQLite database.

| Check | Result |
|---|---|
| Python dependency installation | Pass (requirements-dev.txt) |
| Backend integration tests | 7 passed |
| Frontend dependency installation | Pass (package-lock.json included) |
| Vitest financial calculations | 4 passed |
| TypeScript and Vite production build | Pass |
| Headless Chromium smoke test | Pass: registration, sample data, transaction create/edit/delete, create budget/goal, local insights, theme change, mobile menu, sign out |
| Desktop and mobile visual review | Pass: dashboard charts rendered, responsive cards; transaction table scrolls horizontally on small screens |
| Isolated-account REST operations | Pass for tested transaction, budget, goal operations |
| CSV import/export | API tests pass, including invalid batch rollback and spreadsheet formula escaping |
| Gemini | Mocked success/error branches pass, real service not called |
| Cloud PostgreSQL (Neon) | Configured via SQLAlchemy + psycopg; no live connection tested |
| Render and Vercel | Configuration and instructions included; not deployed or verified on user's accounts |
| GitHub Actions | Workflow provided; not executed on GitHub here |

Known warnings: Vite reports a large JS bundle (about 683 kB minified, 194 kB gzip), principally chart dependencies; build still passes. Pytest reports an upstream Starlette/AnyIO deprecation warning. Recharts 2.x emits maintenance/deprecation notice; plan an upgrade before a production release. Security behavior has functional tests, not a security audit. Review the README limitations. Do not enter real financial data until production hardening has been completed.
