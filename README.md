# FastAPI Delivery Worker Lab

A small, vendor-neutral FastAPI and SQLAlchemy reference for idempotent job claims
and token-and-state-checked completion on PostgreSQL.

This is newly built first-party engineering proof. It is not a paid-client case
study, production package, certification, or claim of prior SQLAlchemy/Alembic client
delivery.

## Reliability path

```mermaid
flowchart LR
    A["Claim request"] --> B{"Unique tenant + external key?"}
    B -->|"new"| C["201 Created + one-time completion token"]
    B -->|"duplicate"| D["200 OK + existing run, no token"]
    C --> E["Store only the SHA-256 token hash"]
    E --> F{"Atomic completion guard"}
    F -->|"matching run, state, and token"| G["200 OK + persisted result digest"]
    F -->|"wrong or replayed token"| H["409 Conflict + no state change"]
```

| Request | Durable outcome |
| --- | --- |
| first claim | one `running` row and one raw completion token |
| duplicate claim | same run ID; raw token is never returned again |
| valid completion | one atomic `running -> succeeded` transition |
| wrong or replayed completion | `409`; the stored run is unchanged |
| malformed input | `422`; no job row is created |

## What it proves

- FastAPI request validation and explicit HTTP outcomes;
- SQLAlchemy 2.0 models and transactional sessions;
- a database-enforced `(tenant_id, external_key)` idempotency boundary;
- one completion token returned only to the winning claimant;
- SHA-256 storage of the completion token rather than the raw secret;
- an atomic `running -> succeeded` update guarded by run ID, token, and state;
- rejection of incorrect or replayed completion attempts;
- exact release attribution on health and job records;
- an Alembic migration for the schema; and
- Docker Compose and CI gates against PostgreSQL 17.

## Run the evidence

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
mypy app tests
pip-audit . --strict
alembic upgrade head
pytest -q
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

To run the PostgreSQL container path:

```bash
docker compose up --build
```

Then open `http://localhost:8000/docs` or call `GET /health`.

To rerun the behavior suite against that PostgreSQL instance from the host:

```bash
TEST_DATABASE_URL=postgresql+psycopg://delivery_lab:delivery_lab@localhost:54329/delivery_lab_test pytest -q
```

The database-backed test harness refuses any database name except
`delivery_lab_test`.

## Security

CI uses read-only repository permissions and audits installed dependencies before
running source and database gates. See [SECURITY.md](SECURITY.md) for the reporting
boundary. The sample deliberately contains no production credentials or customer
data.

## Important boundary

The sample contains no credentials, customer data, production URLs, private Liulum
rules, or claims about unknown buyer systems. A real deployment must add its own
authentication, tenant authorization, secret rotation, retry/backoff policy, expiry
and recovery rules, observability, backup/restore proof, and provider-specific
delivery semantics.

The API field remains named `lease_token`, but this sample does not implement a
time-bound lease. It has no expiry, renewal, takeover, heartbeat, generation number,
or stale-worker fencing. Those would require additional state and tests before they
could be claimed.
