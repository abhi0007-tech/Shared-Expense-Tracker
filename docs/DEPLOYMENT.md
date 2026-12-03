# Deployment

## Render + Neon

1. Create a Neon PostgreSQL database. Keep its connection URL private.
2. In Render, choose **New > Blueprint** and connect this repository's `main` branch.
3. Set `DATABASE_URL` to the Neon URL, keeping its SSL settings.
4. Confirm `SECRET_KEY` is generated and `SEED_DEMO=false`, then deploy.
5. Open the Render URL and check `/api/health`.

The Docker image serves both React and FastAPI. Startup applies database migrations.
Keep `SECRET_KEY` stable; changing it signs users out. Data stays in PostgreSQL across restarts.
Free hosting can have usage limits and idle delays.

## Move existing data

Keep the hosted app empty until the transfer is finished.

1. Back up the local database and stop the local app.
2. Apply the same Alembic migrations to both PostgreSQL databases.
3. Set `PYTHONPATH=backend`, `SOURCE_DATABASE_URL`, and `TARGET_DATABASE_URL` privately in your shell.
4. Run `python -m app.transfer` using the project virtual environment.
5. Point the hosted app at the destination and check existing logins, Group IDs, and balances.

Use a direct Neon connection for the transfer. The tool preserves accounts and records,
refuses a nonempty destination, and rolls back if copying fails.
Never commit passwords, connection URLs, or database dumps.
