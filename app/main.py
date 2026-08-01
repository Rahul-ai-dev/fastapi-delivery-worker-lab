import os
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_session
from app.models import JobRun
from app.schemas import (
    ClaimRequest,
    ClaimResponse,
    CompleteRequest,
    HealthResponse,
    RunResponse,
)
from app.service import claim_run, complete_run

app = FastAPI(title="Delivery Worker Lab", version="0.1.0")
SessionDependency = Annotated[Session, Depends(get_session)]


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        status="ok",
        source_revision=os.getenv("SOURCE_REVISION", "unknown"),
    )


@app.post("/v1/runs/claim", response_model=ClaimResponse)
def claim(
    request: ClaimRequest,
    response: Response,
    session: SessionDependency,
) -> ClaimResponse:
    run, lease_token, claimed = claim_run(session, request)
    response.status_code = status.HTTP_201_CREATED if claimed else status.HTTP_200_OK
    return ClaimResponse(
        run_id=run.id,
        claimed=claimed,
        status=run.status,
        release_ref=run.release_ref,
        lease_token=lease_token,
    )


@app.post("/v1/runs/{run_id}/complete", response_model=RunResponse)
def complete(
    run_id: str,
    request: CompleteRequest,
    session: SessionDependency,
) -> JobRun:
    if session.get(JobRun, run_id) is None:
        raise HTTPException(status_code=404, detail="run not found")

    run = complete_run(session, run_id, request.lease_token, request.result_digest)
    if run is None:
        raise HTTPException(status_code=409, detail="lease invalid or run already terminal")
    return run


@app.get("/v1/runs/{run_id}", response_model=RunResponse)
def get_run(run_id: str, session: SessionDependency) -> JobRun:
    run = session.get(JobRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="run not found")
    return run
