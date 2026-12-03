# Shared Space · Shared Shopping & Expense Tracker

A mobile-friendly space for couples, roommates, and small groups to plan shopping, claim items, split expenses, and keep track of repayments. A portfolio demo for shared living.

**Stack:** React 19 + Vite, FastAPI, SQLAlchemy 2, PostgreSQL 16, Alembic. The production container serves the frontend and API from the same origin. Polling refreshes group data every three seconds. There are no WebSockets or automatic write retries.

Repository: https://github.com/abhi0007-tech/Shared-Expense-Tracker

## Run locally

Install Docker Desktop and start its engine. From the project root:

```sh
cp .env.example .env
# Set SECRET_KEY in .env to a random secret (at least 32 characters).
# Generate one with: python -c "import secrets; print(secrets.token_urlsafe(48))"
docker compose up --build
```

Open http://localhost:8000. The container runs Alembic migrations and seeds fictional demo data on first startup. PostgreSQL persists in the `postgres-data` Docker volume.

On Windows PowerShell, use `Copy-Item .env.example .env` instead of `cp`.

### Fictional demo accounts

| Name | Username | Password |
| --- | --- | --- |
| Asha | asha | shared-demo-2026 |
| Rohan | rohan | shared-demo-2026 |
| Mira | mira | shared-demo-2026 |

They share **The Mango House**, with a shopping list and a ₹900 dinner split three ways. Set `SEED_DEMO=false` for an unseeded installation. Demo accounts and their group are intentionally shared publicly; use fictional data only. Seeding is idempotent and never resets existing activity.

For two independent accounts, use separate browser windows/profiles or independent tabs. Authentication lives in `sessionStorage`, so accounts are separate per tab and close with the session. Open a fresh tab directly rather than duplicating a signed-in tab.

### Development without the app container

Requires Python 3.12+, Node 22+, and a PostgreSQL database. Start just PostgreSQL with `docker compose up -d db`, or supply an existing database.

```sh
python -m venv .venv
# Activate .venv (Windows: .venv\Scripts\Activate.ps1; Unix: source .venv/bin/activate)
pip install -r backend/requirements.txt
npm ci --prefix frontend
```

Export environment variables in each backend terminal (a `.env` file is used by Docker Compose; it is not loaded automatically by these commands):

```sh
export PYTHONPATH=backend
export DATABASE_URL=postgresql+psycopg://kulfi:kulfi-local-only@localhost:5432/kulfi
export SECRET_KEY=replace-with-a-random-secret-of-at-least-32-characters
export SEED_DEMO=true
alembic -c backend/alembic.ini upgrade head
python -m app.seed
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

PowerShell equivalents are `$env:PYTHONPATH='backend'`, `$env:DATABASE_URL='...'`, `$env:SECRET_KEY='...'`, and `$env:SEED_DEMO='true'`.

In a second terminal run `npm run dev --prefix frontend`, then open http://127.0.0.1:5173. Vite proxies `/api` to FastAPI. For production assets run `npm run build --prefix frontend`, then restart FastAPI and open port 8000. API documentation is at `/docs`; database health is at `/api/health`.

## What ships

- Sign-up/sign-in with Argon2 password hashes and expiring JWTs; group creation and a short six-character group ID. Share the ID and use Join group to enter it; existing invite links continue to work. Every group read/write checks membership, and membership has a composite primary key.
- Shared list with add/edit/remove, claim/release, and bought status. Group-scoped database locks serialize mutations across API workers; claim conflicts identify the winner.
- Standalone expenses, payer selection, selected participants, equal, percentage, and exact-amount splits with live previews, and a date picker for expenses, purchases, and repayments. Activity includes separate month and year selectors, exact-date and inclusive date-range filters, and transaction-type filtering, with totals for visible entries. Records show the weekday and full date. All-time balances remain unchanged by history filters. Amounts are integer paise. Equal splits distribute remainder paise in member order; percentage splits use the largest remainder method (member ID breaks ties). Percentage inputs allow two decimal places and must total 100%; exact shares must sum to the bill. The server validates every selected member and all totals.
- Pairwise balances offset opposite debts; expense and repayment history; full or partial external repayments. Users record repayments they personally made. Overpayments are rejected.
- Atomic **Bought & paid**: selected items, expense, and shares commit in one transaction. A unique `(group_id, request_id)` plus payload fingerprint makes retries idempotent. The client preserves the exact request after uncertain failures and offers a manual retry. A changed payload or another user's reuse returns 409. Concurrent purchases of overlapping items cannot both succeed.
- Responsive layouts, keyboard focus indicators, labeled controls, dialog focus trapping, error messages, and empty states.

## Verification

Use a **dedicated disposable test database**: the test fixtures drop and rebuild the application tables.

```sh
# With the virtual environment active and PYTHONPATH=backend:
export DATABASE_URL=postgresql+psycopg://kulfi:kulfi@localhost:5432/kulfi_test
export SECRET_KEY=test-only-secret-at-least-32-characters
alembic -c backend/alembic.ini upgrade head
pytest -q
npm run build --prefix frontend
```

The ordered tests cover:

1. Account creation/login, two-person invite join, outsider denial, duplicate invite reopening.
2. Simultaneous claim requests: one winner and one named conflict, own-claim release, editing, removal, and bought status.
3. ₹900/3 = ₹300 each; ₹100/3 = ₹33.34 + ₹33.33 + ₹33.33; invalid payer/share/amount rejection.
4. ₹300 debt minus ₹100 repayment = ₹200 for both users, repayment history, overpayment protection, and opposite debt offsets.
5. Injected expense-write failure rolls back item changes; lost-response retry produces one expense; simultaneous identical requests return the same expense; different overlapping requests produce one purchase and one conflict.

GitHub Actions runs PostgreSQL integration tests, migration upgrade/downgrade/upgrade, and the React production build. Without `DATABASE_URL`, tests use SQLite for a quick smoke check; PostgreSQL remains the deployment database.

With FastAPI running at `127.0.0.1:8000`, run `npm test --prefix frontend` for the live React DOM integration flow. It signs up two fictional accounts, creates a group, joins by its short ID, verifies polling and claims, records a purchase, and checks a partial repayment in both app instances. It writes test data into the running database, so point it at a disposable database. This is an interface integration test, not a browser or visual viewport test.

Build-session results and remaining manual checks are recorded in [VERIFICATION.md](VERIFICATION.md).

## Publish with persistent shared data

The app uses one PostgreSQL database for all visitors. Groups, purchases, balances, and repayments persist across refreshes and app restarts. A public deployment does not require the developer's computer to stay online.

The main `render.yaml` provisions a free Render web service and requires an external persistent PostgreSQL `DATABASE_URL` (for example, Neon). It deliberately does not create Render's expiring free database. Render serves both the React app and API from the same HTTPS origin.

1. Publish this project to a GitHub repository and connect it in Render.
2. Create a Neon PostgreSQL database and keep its TLS connection string private.
3. Deploy `render.yaml` through Render's Blueprint flow and enter that connection string as `DATABASE_URL`.
4. Keep Render's generated `SECRET_KEY` stable. `SEED_DEMO=false` prevents shared demo accounts from being inserted on deployment.
5. Startup applies Alembic migrations automatically. Check `/api/health` at the returned public URL.

Free Render web services can sleep when idle; a slow first visit does not erase the database. Render's free PostgreSQL database expires after 30 days, so it is excluded from this setup. Neon has usage limits; persistence is subject to the provider's account and plan terms. See [Render's limits](https://render.com/docs/free) and [Neon's plan information](https://neon.com/pricing). Maintain database backups for important data.

### Immediate temporary sharing

For a short demonstration, Cloudflare Quick Tunnels can expose the running app with `cloudflared tunnel --url http://127.0.0.1:8000 --protocol http2`. Use the HTTPS URL printed by the official client. All visitors use the same local PostgreSQL database, so refreshing or switching devices does not reset saved records.

This is a temporary sharing link, not permanent hosting. The computer, PostgreSQL, app, and tunnel must stay running. Restarting the tunnel can change the URL. For a stable service independent of this computer, use the hosted setup above. See [Cloudflare's Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/).

### Keep the current local data when moving online

Do not publish database dumps, account details, or connection strings in Git. The included transfer tool copies records directly between two PostgreSQL databases without writing a data archive:

1. Back up the source database. Stop the local app during the final cutover so users cannot keep writing to the old database afterward.
2. Apply the same Alembic migrations to the source and destination. The destination must have no application records; leave demo seeding disabled.
3. Set `SOURCE_DATABASE_URL` and `TARGET_DATABASE_URL` securely in the shell, then run `python -m app.transfer` with `PYTHONPATH=backend`.
4. The tool copies accounts (including password hashes), group IDs, memberships, shopping items, expenses, shares, and repayments in one destination transaction. It refuses to overwrite a populated destination and updates ID sequences for future inserts.
5. Point the public app at the destination, sign in with your username and existing password, and verify the same group ID, items, history, and balances. Use the public app for all new writes.

### Username sign-in

New accounts need a display name, a unique username, and a password; no email is collected or required. Usernames are case-insensitive and allow 3-32 letters, numbers, dots, underscores, or hyphens, starting with a letter or number.

Existing accounts keep their user IDs, password hashes, groups, and financial history. Migration derives a username from the previous email prefix, adding a suffix if needed to avoid duplicates. Legacy email values remain internal migration data and are not returned by the account API. Existing demo usernames are `asha`, `rohan`, and `mira`.

## Project layout

```text
backend/app/main.py          App composition, health endpoint, frontend serving
backend/app/routers/         Account, group, shopping, and expense endpoints
backend/app/services/        Expense validation, splits, writes, and balances
backend/app/schemas.py       Validated API request bodies
backend/app/dependencies.py  Authentication and group access dependencies
backend/app/security.py      Password hashing and signed login tokens
backend/app/models.py        SQLAlchemy database models
backend/app/db.py            Database engine and sessions
backend/app/seed.py          Optional fictional demo data
backend/app/transfer.py      PostgreSQL data transfer utility
backend/migrations/         Versioned PostgreSQL schema
backend/tests/              Integration and concurrency checks
frontend/src/main.jsx       React entry point
frontend/src/App.jsx        Application layout and screen composition
frontend/src/components/    Forms, dialogs, navigation, and feature views
frontend/src/hooks/         Application state, mutations, and polling
frontend/src/api/           HTTP client
frontend/src/utils/         Money, dates, splits, and session storage
frontend/src/styles/        Shared and feature styles, imported in order
frontend/src/tests/         Component, refresh, and live API flow checks
compose.yaml                Local PostgreSQL + production app
render.yaml                 Free-tier deployment Blueprint
.github/workflows/          PostgreSQL, formatting, and deployment-image CI
```

## Maintaining the code

Install Python development tools with `pip install -r backend/requirements-dev.txt`.
Run `ruff check backend/app` and `ruff format --check backend/app` from the repository root.
Use `ruff format backend/app` to format Python changes.

Run `npm run format --prefix frontend` to format React, JavaScript, and CSS changes,
or `npm run format:check --prefix frontend` to check without editing. CI checks both
frontend and backend formatting alongside the existing behavior tests.

Frontend tests live in `frontend/src/tests/` and import components directly, without
mounting the application entry point. Run them with `npm test --prefix frontend` while
the API is running. The live flow uses `http://127.0.0.1:8000` by default; set
`TEST_API_URL` to use a separate API instance and disposable test database.

MIT licensed. No payment processor is connected: repayments record transfers made outside the app.
