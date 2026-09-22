from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User


def test_root_endpoint(client: TestClient):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "CareerAgentOS"
    assert data["status"] == "running"


def test_health_endpoint(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_user_creation_and_login(client: TestClient):
    # 1. Create user
    create_res = client.post(
        "/api/v1/users",
        json={
            "email": "newuser@example.com",
            "full_name": "New User",
            "password": "securepassword123",
        },
    )
    assert create_res.status_code == 201
    user_data = create_res.json()
    assert user_data["email"] == "newuser@example.com"
    assert "id" in user_data

    # 2. Login token
    token_res = client.post(
        "/api/v1/auth/token",
        data={
            "username": "newuser@example.com",
            "password": "securepassword123",
        },
    )
    assert token_res.status_code == 200
    token_data = token_res.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"

    # 3. Get /me
    me_res = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "newuser@example.com"


def test_unauthenticated_me_access(client: TestClient):
    response = client.get("/api/v1/users/me")
    assert response.status_code == 401
