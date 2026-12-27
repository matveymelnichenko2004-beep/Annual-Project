from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Connection, delete, select, update

from app.ml.features import direction_from_change
from app.models import AuthSession, Prediction
from scripts import load_press_releases, seed_model_version

PRIVATE_TEXT = "Уникальный пользовательский текст. Банк России допускает снижение ставки."
CUSTOM = {
    "meeting_date": "2026-10-23",
    "rate_current": 14.0,
    "text": PRIVATE_TEXT,
}


def sign_in(client: TestClient, email: str = "first@example.org") -> dict[str, str]:
    user = {"email": email, "name": "Test", "password": "test-password"}
    assert client.post("/auth/register", json=user).status_code == 201
    return login(client, email)


def login(client: TestClient, email: str) -> dict[str, str]:
    response = client.post("/auth/login", data={"username": email, "password": "test-password"})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_info_and_catalog(client: TestClient) -> None:
    info = client.get("/info")
    assert info.status_code == 200
    assert info.json()["feature_count"] == 21
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json").json()["paths"]
    assert schema["/history"]["delete"]["security"]
    assert schema["/forward"]["post"]["security"]
    assert client.get("/models").json()[0]["version"] == info.json()["version"]
    item = client.get("/press-releases?limit=1").json()[0]
    detail = client.get(f"/press-releases/{item['id']}").json()
    assert detail["text_clean"] and "rate_next" not in detail
    assert client.get("/press-releases/999999").status_code == 404


def test_seeding_is_idempotent(client: TestClient) -> None:
    assert load_press_releases.load() == 0
    seed_model_version.seed()
    assert len(client.get("/models").json()) == 1


def test_protected_routes(client: TestClient) -> None:
    assert client.post("/forward", json=CUSTOM).status_code == 401
    assert client.get("/history").status_code == 401
    assert client.delete("/history").status_code == 401
    assert client.post("/auth/logout").status_code == 401


def test_sessions_are_independent(client: TestClient, connection: Connection) -> None:
    first = sign_in(client)
    second = login(client, "first@example.org")
    assert first != second
    assert client.post("/auth/logout", headers=first).status_code == 204
    assert client.get("/auth/me", headers=first).status_code == 401
    assert client.get("/history", headers=second).status_code == 200
    connection.execute(
        update(AuthSession).values(expires_at=datetime.now(UTC) - timedelta(minutes=1))
    )
    assert client.get("/history", headers=second).status_code == 401


def test_invalid_forecasts(client: TestClient) -> None:
    headers = sign_in(client)
    for payload in [
        {},
        {"press_release_id": 0},
        {"press_release_id": True},
        {"text": "hello"},
        {**CUSTOM, "press_release_id": 15},
        {**CUSTOM, "rate_next": 15.0},
        {**CUSTOM, "text": "   "},
        {**CUSTOM, "text": "abc\x00def"},
        {**CUSTOM, "rate_current": -1},
    ]:
        assert client.post("/forward", headers=headers, json=payload).status_code == 422
    missing = client.post("/forward", headers=headers, json={"press_release_id": 999999})
    assert missing.status_code == 404
    early = client.post("/forward", headers=headers, json={**CUSTOM, "meeting_date": "2011-01-01"})
    assert early.status_code == 400
    assert client.get("/history", headers=headers).json()["total"] == 0


def test_shared_history_and_ownership(client: TestClient, connection: Connection) -> None:
    first = sign_in(client)
    second = sign_in(client, "second@example.org")
    release_id = client.get("/press-releases?limit=1").json()[0]["id"]
    for headers in [first, second]:
        response = client.post("/forward", json={"press_release_id": release_id}, headers=headers)
        assert response.status_code == 200
        assert response.json()["source"] == "official"
    response = client.post("/forward", json=CUSTOM, headers=first)
    assert response.status_code == 200
    data = response.json()
    assert data["press_release_id"] is None
    assert data["previous_meeting_date"] == "2026-09-11"
    assert len(data["macro"]) == 3
    assert all(value["available_at"] < data["meeting_date"] for value in data["macro"].values())
    payload = connection.scalar(
        select(Prediction.input_payload).where(Prediction.id == data["prediction_id"])
    )
    assert payload is not None and payload["request"] == CUSTOM

    history = client.get("/history", headers=second)
    assert history.json()["total"] == 3
    assert PRIVATE_TEXT not in history.text
    assert all(
        "user_id" not in row and "input_payload" not in row for row in history.json()["items"]
    )
    filtered = client.get(f"/history?press_release_id={release_id}", headers=second).json()
    assert filtered["total"] == 2
    assert [row["is_mine"] for row in filtered["items"]] == [True, False]
    assert client.get("/history?source=custom", headers=second).json()["total"] == 1
    assert len(client.get("/history?offset=1&limit=1", headers=second).json()["items"]) == 1
    assert client.delete("/history", headers=first).json() == {"deleted": 2}
    assert client.delete("/history", headers=first).json() == {"deleted": 0}
    remaining = client.get("/history", headers=first).json()
    assert remaining["total"] == 1
    assert not remaining["items"][0]["is_mine"]


def test_stats(client: TestClient) -> None:
    client.get("/health")
    empty = client.get("/stats").json()
    assert empty["total_calls"] == 0 and empty["p50_duration_ms"] is None
    client.get("/info")
    client.get("/history")
    stats = client.get("/stats").json()
    assert stats["total_calls"] == 3
    assert 0 <= stats["p50_duration_ms"] <= stats["p95_duration_ms"] <= stats["p99_duration_ms"]


def test_notebook_test_split(client: TestClient) -> None:
    # Прогнозы на 23 тестовых заседания из таблицы в конце ml.ipynb.
    expected = [
        16.57,
        16.17,
        15.84,
        15.88,
        16.26,
        18.49,
        19.47,
        21.54,
        21.04,
        21.11,
        20.79,
        20.73,
        19.40,
        17.27,
        16.24,
        16.09,
        15.84,
        15.00,
        14.33,
        13.86,
        13.89,
        13.58,
        13.71,
    ]
    headers = sign_in(client)
    releases = client.get("/press-releases?limit=23").json()
    for release, predicted in zip(reversed(releases), expected, strict=True):
        response = client.post(
            "/forward", headers=headers, json={"press_release_id": release["id"]}
        )
        assert response.status_code == 200
        result = response.json()
        assert result["predicted_rate"] == pytest.approx(predicted, abs=0.005)
        assert result["previous_meeting_date"] < result["meeting_date"]
        assert all(
            obs["available_at"] < release["meeting_date"] for obs in result["macro"].values()
        )


def test_direction_threshold() -> None:
    assert [direction_from_change(x) for x in (-0.251, -0.25, 0, 0.25, 0.251)] == [-1, 0, 0, 0, 1]


def test_same_release_via_both_inputs(client: TestClient) -> None:
    headers = sign_in(client)
    release_id = client.get("/press-releases?limit=1").json()[0]["id"]
    details = client.get(f"/press-releases/{release_id}").json()
    by_id = client.post("/forward", headers=headers, json={"press_release_id": release_id})
    by_text = client.post(
        "/forward",
        headers=headers,
        json={
            "meeting_date": details["meeting_date"],
            "rate_current": details["rate_current"],
            "text": details["text_clean"],
        },
    )
    assert by_id.status_code == by_text.status_code == 200
    for field in ("macro", "predicted_rate", "predicted_class", "previous_meeting_date"):
        assert by_id.json()[field] == by_text.json()[field]


def test_empty_session_and_mismatched_owner(client: TestClient, connection: Connection) -> None:
    first = sign_in(client)
    second = sign_in(client, "other@example.org")
    first_id = client.get("/auth/me", headers=first).json()["id"]
    other_id = client.get("/auth/me", headers=second).json()["id"]
    connection.execute(
        update(AuthSession).where(AuthSession.user_id == first_id).values(user_id=other_id)
    )
    assert client.get("/auth/me", headers=first).status_code == 401
    connection.execute(delete(AuthSession))
    assert client.get("/auth/me", headers=second).status_code == 401
