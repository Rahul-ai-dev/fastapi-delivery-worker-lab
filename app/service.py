import hashlib
import secrets
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import JobRun
from app.schemas import ClaimRequest


def hash_lease_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def claim_run(session: Session, request: ClaimRequest) -> tuple[JobRun, str | None, bool]:
    lease_token = secrets.token_urlsafe(32)
    run = JobRun(
        id=str(uuid4()),
        tenant_id=request.tenant_id,
        external_key=request.external_key,
        release_ref=request.release_ref,
        lease_token_hash=hash_lease_token(lease_token),
    )
    session.add(run)

    try:
        session.commit()
        return run, lease_token, True
    except IntegrityError:
        session.rollback()

    existing = session.scalar(
        select(JobRun).where(
            JobRun.tenant_id == request.tenant_id,
            JobRun.external_key == request.external_key,
        )
    )
    if existing is None:
        raise RuntimeError("unique claim lost without a durable winner")
    return existing, None, False


def complete_run(
    session: Session, run_id: str, lease_token: str, result_digest: str
) -> JobRun | None:
    token_hash = hash_lease_token(lease_token)
    statement = (
        update(JobRun)
        .where(
            JobRun.id == run_id,
            JobRun.status == "running",
            JobRun.lease_token_hash == token_hash,
        )
        .values(
            status="succeeded",
            result_digest=result_digest,
            completed_at=datetime.now(UTC),
        )
    )
    result = session.execute(statement)
    if result.rowcount != 1:  # type: ignore[attr-defined]
        session.rollback()
        return None

    session.commit()
    return session.get(JobRun, run_id)
