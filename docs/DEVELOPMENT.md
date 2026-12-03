# Development

Requires Python 3.12+, Node 22+, and PostgreSQL. These commands use PowerShell.

## Start the app

From the project root, with Docker Desktop running and `.env` configured:

```powershell
docker compose up -d db
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
npm ci --prefix frontend
$env:PYTHONPATH='backend'
$env:DATABASE_URL='postgresql+psycopg://kulfi:kulfi-local-only@localhost:5432/kulfi'
$env:SECRET_KEY=.venv/Scripts/python -c "import secrets; print(secrets.token_urlsafe(48))"
.venv/Scripts/python -m alembic -c backend/alembic.ini upgrade head
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

If you changed the database password in `.env`, update `DATABASE_URL` too.
The Python commands do not load `.env` automatically.

In another terminal, run `npm run dev --prefix frontend` and open
[localhost:5173](http://localhost:5173). API docs: [localhost:8000/docs](http://localhost:8000/docs).

## Run checks

**Use a separate, disposable database. Backend tests delete and rebuild its tables.**
Run in a new PowerShell terminal (create `kulfi_test` only once):

```powershell
docker compose exec db createdb -U kulfi kulfi_test
$env:PYTHONPATH='backend'
$env:DATABASE_URL='postgresql+psycopg://kulfi:kulfi-local-only@localhost:5432/kulfi_test'
$env:SECRET_KEY='test-only-secret-at-least-32-characters'
.venv/Scripts/python -m pytest -q
.venv/Scripts/python -m uvicorn app.main:app --port 8001
```

In another terminal:

```powershell
$env:TEST_API_URL='http://127.0.0.1:8001'
npm test --prefix frontend
npm run build --prefix frontend
```

The frontend flow test creates fictional accounts and purchases in that API's database.

## Formatting

```powershell
npm run format --prefix frontend
.venv/Scripts/python -m ruff format backend/app
.venv/Scripts/python -m ruff check backend/app
```

CI checks formatting, tests, migrations, and the production container.
