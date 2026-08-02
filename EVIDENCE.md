# Verification evidence

Status: published and independently rerun by GitHub Actions on 2026-08-01.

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
| GitHub Actions PostgreSQL verification | pass, run `30707735263` |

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

The CI workflow grants only read access to repository contents, cancels superseded
runs, and caps verification at ten minutes. The first public run passed every step
in 55 seconds: [GitHub Actions run 30707735263](https://github.com/Rahul-ai-dev/fastapi-delivery-worker-lab/actions/runs/30707735263).

## Truth boundary

This is newly built first-party engineering proof. It is not paid-client work,
production certification, a customer case study, or evidence of revenue. The
repository and its passing workflow are public; that still does not turn this
reference into buyer work or production certification.

The evidence proves a one-time completion token checked together with run state. It
does not prove token expiry, renewal, worker takeover, heartbeats, generation fencing,
or stale-worker recovery.
