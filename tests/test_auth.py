from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

from app.config import settings

USER_DATA = {
    "email": "alex@example.com",
    "name": "Alex",
    "password": "TestPassword123",
}


def register_test_user(client: TestClient) -> dict:
    response = client.post(
        "/auth/register",
        json=USER_DATA,
    )

    assert response.status_code == 201

    return response.json()


# 1. Access without token
def test_me_without_token(client: TestClient) -> None:
    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Not authenticated"
    }


# 2. Successful registration
def test_register_user(client: TestClient) -> None:
    data = register_test_user(client)

    assert isinstance(data["id"], int)
    assert data["email"] == USER_DATA["email"]
    assert data["name"] == USER_DATA["name"]

    assert "password" not in data
    assert "hashed_password" not in data


# 3. Duplicate registration
def test_register_duplicate_email(client: TestClient) -> None:
    register_test_user(client)

    response = client.post(
        "/auth/register",
        json=USER_DATA,
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Email already registered"
    }


# 4. Invalid registration data
def test_register_invalid_data(client: TestClient) -> None:
    invalid_password = "123"

    response = client.post(
        "/auth/register",
        json={
            "email": "invalid-email",
            "name": "A",
            "password": invalid_password,
        },
    )

    assert response.status_code == 422

    errors = response.json()["detail"]

    assert len(errors) == 3

    fields = {error["loc"][-1] for error in errors}

    assert fields == {"email", "name", "password"}

    for error in errors:
        assert "input" not in error
        assert "ctx" not in error

    assert invalid_password not in response.text


# 5. Incorrect password
def test_login_wrong_password(client: TestClient) -> None:
    register_test_user(client)

    response = client.post(
        "/auth/login",
        data={
            "username": USER_DATA["email"],
            "password": "wrong_password",
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid email or password"
    }


# 6. Successful login and protected route
def test_login_and_get_me(client: TestClient) -> None:
    registered_user = register_test_user(client)

    login_response = client.post(
        "/auth/login",
        data={
            "username": USER_DATA["email"],
            "password": USER_DATA["password"],
        },
    )

    assert login_response.status_code == 200

    token_data = login_response.json()

    assert token_data["token_type"] == "bearer"
    assert token_data["access_token"]

    token = token_data["access_token"]

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 200
    assert response.json() == registered_user


# 7. Token signed with a wrong secret
def test_me_with_invalid_token(client: TestClient) -> None:
    user = register_test_user(client)

    wrong_secret = (
        settings.jwt_secret.get_secret_value() + "-wrong"
    )

    invalid_token = jwt.encode(
        {
            "sub": str(user["id"]),
            "jti": "test-token",
            "exp": datetime.now(UTC) + timedelta(minutes=30),
        },
        wrong_secret,
        algorithm="HS256",
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {invalid_token}"
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or expired token"
    }


# 8. Expired token
def test_me_with_expired_token(client: TestClient) -> None:
    user = register_test_user(client)

    expired_token = jwt.encode(
        {
            "sub": str(user["id"]),
            "jti": "test-token",
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256",
    )

    response = client.get(
        "/auth/me",
        headers={
            "Authorization": f"Bearer {expired_token}"
        },
    )

    assert response.status_code == 401
    assert response.json() == {
        "detail": "Invalid or expired token"
    }
