# Verification evidence

Status: locally verified on 2026-08-01; not yet published or remotely verified.

## Environment

- host Python 3.11.15;
- container Python 3.12.13;
- Docker server 29.6.1; and
- PostgreSQL 17.10 in the Compose service.

## Gates

| Gate | Result |
| --- | --- |
| `ruff check .` | pass, no findings |
| `mypy app tests` | pass, 8 source files |
| `pip-audit . --strict` | pass, no known vulnerable dependencies |
| high-confidence credential-pattern scan | pass; no matches or `.env` files |
| fresh `alembic upgrade head` | pass on SQLite and PostgreSQL |
| `pytest -q` on SQLite | 7 passed, no warnings |
| `pytest -q` on PostgreSQL | 7 passed, no warnings |
| `docker compose config --quiet` | pass |
| `docker compose up --build -d --wait` | API healthy; PostgreSQL healthy |

The black-box container smoke produced these HTTP outcomes:

```json
{
  "claim": 201,
  "complete": 200,
  "duplicate": 200,
  "duplicate_token_exposed": false,
  "health": 200,
  "replay": 409,
  "same_run": true
}
```

Container logs independently showed the PostgreSQL Alembic upgrade to
`0001_job_runs` before Uvicorn started.

The prepared CI workflow grants only read access to repository contents, cancels
superseded runs, and caps verification at ten minutes.

## Truth boundary

This is newly built first-party engineering proof. It is not paid-client work,
production certification, a customer case study, or evidence of revenue. The
prepared GitHub Actions workflow has not run remotely until the repository is
published.
