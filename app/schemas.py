from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClaimRequest(BaseModel):
    tenant_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    external_key: str = Field(min_length=1, max_length=128)
    release_ref: str = Field(min_length=7, max_length=128)


class ClaimResponse(BaseModel):
    run_id: str
    claimed: bool
    status: str
    release_ref: str
    lease_token: str | None = None


class CompleteRequest(BaseModel):
    lease_token: str = Field(min_length=32, max_length=128)
    result_digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class RunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    external_key: str
    release_ref: str
    status: str
    attempt: int
    result_digest: str | None
    created_at: datetime
    completed_at: datetime | None


class HealthResponse(BaseModel):
    status: str
    source_revision: str
