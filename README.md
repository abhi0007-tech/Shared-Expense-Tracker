# Shared Space

A mobile-friendly app for shared shopping, expenses, and repayments.

[Open Shared Space on Render](https://shared-expense-tracker-3n6d.onrender.com/)

**Built with:** React, FastAPI, SQLAlchemy, PostgreSQL, and Alembic.

## Features

- Create groups and join using a six-character Group ID.
- Add shopping items, claim them, and record purchases.
- Split bills equally, by percentage, or by exact amounts.
- See what you owe in red and what you are owed in green.
- Record repayments and filter activity by date, month, or year.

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
