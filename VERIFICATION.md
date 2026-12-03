# Verification status

## Passed locally

- PostgreSQL 16 integration checks cover 18 tests: accounts, case-insensitive username login, group membership isolation, invite and short-ID joins, duplicate prevention, code collision retries, concurrent item claims, item lifecycle, equal/percentage/exact splits, integer paise rounding, dates, balances, repayments, transactional rollback, and purchase idempotency.
- Seventeen account/application tests and the dedicated PostgreSQL data-transfer test passed during the latest account/persistence update.
- Four React DOM tests pass: date/month/year/range/type filtering, leap days and invalid ranges, percentage/exact split previews and validation, and a complete two-account shopping/purchase/partial-repayment flow against live FastAPI and PostgreSQL.
- The React production build passes.
- Alembic migrations upgraded the existing database through `0005`; schema comparison reported no pending changes.
- Existing accounts keep their user IDs, password hashes, group IDs, memberships, items, expenses, shares, and repayments. New accounts require username and password, without collecting email.
- Database-transfer checks verify rollback on a failed share write, preservation of IDs/password hashes/shares, refusal to overwrite populated destinations, and ID sequences that allow new accounts after transfer.
- The local application and `/api/health` respond successfully.

## Verified on GitHub

Repository: https://github.com/abhi0007-tech/Shared-Expense-Tracker

The workflow run at https://github.com/abhi0007-tech/Shared-Expense-Tracker/actions/runs/47054877008 passed migrations, PostgreSQL tests, frontend installation/build, live React tests, deployment image build, and container startup checks for both `/api/health` and the app page.

## Prepared for deployment

- A multistage Dockerfile builds React and serves it through FastAPI.
- `compose.yaml` provides local PostgreSQL with a persistent volume.
- `render.yaml` defines the app service and requires an external PostgreSQL connection. It avoids Render's expiring free database and defaults hosted demo seeding off.
- `python -m app.transfer` can move the current data directly into an empty, equally migrated PostgreSQL database. Credentials and record contents are not printed or stored in source archives.
- GitHub Actions is configured to check migrations, PostgreSQL integration tests, the frontend build, and the live React flow.

## Not yet verified

- Actual mobile viewport rendering and separate real-browser sessions: the browser access host was unavailable; the Windows fallback also stopped because it could not safely determine the current browser URL. DOM and HTTP integration tests do not replace visual browser checks.
- Hosted deployment and remote database persistence: Render and Neon account connections are still required. No public application URL or migrated remote database has been verified.

Source code can be shared independently of the running website. Database contents, credentials, local runtime files, and environment files are excluded from publication.
