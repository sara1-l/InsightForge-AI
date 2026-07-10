def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_register_and_login(client):
    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "password": "securepass123",
            "full_name": "New User",
        },
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "securepass123"},
    )
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()
    assert login_response.cookies.get("refresh_token")


def test_me_requires_auth(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


def test_me_returns_user(client, auth_headers):
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "testuser@example.com"
    assert data["full_name"] == "Test User"


def test_duplicate_register(client):
    payload = {"email": "dup@example.com", "password": "securepass123"}
    assert client.post("/api/v1/auth/register", json=payload).status_code == 201
    assert client.post("/api/v1/auth/register", json=payload).status_code == 409


def test_invalid_login(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_is_case_insensitive(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "MixedCase@Example.COM",
            "password": "securepass123",
            "full_name": "Mixed Case",
        },
    )

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "mixedcase@example.com", "password": "securepass123"},
    )
    assert login_response.status_code == 200
    assert "access_token" in login_response.json()


def test_refresh_requires_cookie(client):
    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 401


def test_refresh_and_logout_flow(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@example.com",
            "password": "securepass123",
            "full_name": "Refresh User",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "refresh@example.com", "password": "securepass123"},
    )
    assert login_response.status_code == 200

    refresh_response = client.post("/api/v1/auth/refresh")
    assert refresh_response.status_code == 200
    assert "access_token" in refresh_response.json()

    logout_response = client.post("/api/v1/auth/logout")
    assert logout_response.status_code == 200

    after_logout_response = client.post("/api/v1/auth/refresh")
    assert after_logout_response.status_code == 401


def test_invalid_refresh_token_returns_unauthorized(client):
    client.cookies.set("refresh_token", "invalid-token", path="/api/v1/auth")
    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 401
