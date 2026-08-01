import hashlib
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

CLAIM = {
    "tenant_id": "tenant-a",
    "external_key": "invoice-sync-42",
    "release_ref": "release-abc1234",
}
RESULT_DIGEST = hashlib.sha256(b"durable result").hexdigest()


def test_health_exposes_release_attribution(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "source_revision": "unknown"}


def test_first_claim_returns_lease_and_duplicate_does_not(client: TestClient) -> None:
    first = client.post("/v1/runs/claim", json=CLAIM)
    duplicate = client.post("/v1/runs/claim", json=CLAIM)

    assert first.status_code == 201
    assert first.json()["claimed"] is True
    assert len(first.json()["lease_token"]) >= 32
    assert duplicate.status_code == 200
    assert duplicate.json() == {
        "run_id": first.json()["run_id"],
        "claimed": False,
        "status": "running",
        "release_ref": CLAIM["release_ref"],
        "lease_token": None,
    }


def test_same_external_key_is_isolated_by_tenant(client: TestClient) -> None:
    first = client.post("/v1/runs/claim", json=CLAIM)
    second = client.post(
        "/v1/runs/claim",
        json={**CLAIM, "tenant_id": "tenant-b"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["run_id"] != second.json()["run_id"]


def test_valid_lease_completes_once_and_persists_digest(client: TestClient) -> None:
    claim = client.post("/v1/runs/claim", json=CLAIM).json()
    complete = client.post(
        f"/v1/runs/{claim['run_id']}/complete",
        json={"lease_token": claim["lease_token"], "result_digest": RESULT_DIGEST},
    )

    assert complete.status_code == 200
    assert complete.json()["status"] == "succeeded"
    assert complete.json()["result_digest"] == RESULT_DIGEST
    assert complete.json()["completed_at"] is not None

    replay = client.post(
        f"/v1/runs/{claim['run_id']}/complete",
        json={"lease_token": claim["lease_token"], "result_digest": RESULT_DIGEST},
    )
    assert replay.status_code == 409


def test_stale_or_wrong_lease_cannot_complete_run(client: TestClient) -> None:
    claim = client.post("/v1/runs/claim", json=CLAIM).json()
    rejected = client.post(
        f"/v1/runs/{claim['run_id']}/complete",
        json={"lease_token": "x" * 40, "result_digest": RESULT_DIGEST},
    )

    assert rejected.status_code == 409
    stored = client.get(f"/v1/runs/{claim['run_id']}")
    assert stored.status_code == 200
    assert stored.json()["status"] == "running"
    assert stored.json()["result_digest"] is None


def test_missing_run_and_invalid_input_fail_closed(client: TestClient) -> None:
    missing = client.post(
        "/v1/runs/not-real/complete",
        json={"lease_token": "x" * 40, "result_digest": RESULT_DIGEST},
    )
    invalid = client.post(
        "/v1/runs/claim",
        json={**CLAIM, "tenant_id": "not allowed"},
    )

    assert missing.status_code == 404
    assert invalid.status_code == 422


def test_concurrent_duplicate_claim_has_one_winner(client: TestClient) -> None:
    def submit() -> tuple[int, dict[str, object]]:
        response = client.post("/v1/runs/claim", json=CLAIM)
        return response.status_code, response.json()

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(lambda _index: submit(), range(2)))

    assert sorted(status for status, _body in outcomes) == [200, 201]
    assert len({body["run_id"] for _status, body in outcomes}) == 1
    assert sum(body["claimed"] is True for _status, body in outcomes) == 1
