# Shared Space

A mobile-friendly app for shared shopping, expenses, and repayments.

**Built with:** React, FastAPI, SQLAlchemy, PostgreSQL, and Alembic.

## Features

- Create groups and join using a six-character Group ID.
- Add shopping items, claim them, and record purchases.
- Split bills equally, by percentage, or by exact amounts.
- See what you owe in red and what you are owed in green.
- Record repayments and filter activity by date, month, or year.

## Run locally

With Docker Desktop running:

```sh
cp .env.example .env
```

On PowerShell, use `Copy-Item .env.example .env` instead.
Set `SECRET_KEY` in `.env` to a random value of at least 32 characters.
You can generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

```sh
docker compose up --build
```

Open [localhost:8000](http://localhost:8000). Saved data stays in the PostgreSQL volume.

**Demo login:** `asha`, `rohan`, or `mira`, with password `shared-demo-2026`.
Use fictional data. Set `SEED_DEMO=false` to start without demo accounts.

## Code structure

```text
frontend/src/components/  Screens, forms, and dialogs
frontend/src/hooks/       State and polling
frontend/src/api/         API requests
frontend/src/utils/       Money, dates, and splits
frontend/src/tests/       Frontend checks
backend/app/routers/      API endpoints
backend/app/services/     Expenses, splits, and balances
backend/migrations/       Database migrations
backend/tests/            Backend checks
```

[Development and tests](docs/DEVELOPMENT.md) | [Deployment and data transfer](docs/DEPLOYMENT.md) | [Verification](VERIFICATION.md)

MIT licensed. Repayments record payments made outside the app.
