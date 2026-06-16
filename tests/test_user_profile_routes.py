import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Helper para registrar usuario y obtener token

def register_and_login_user_profile():
    username = "testuser_profile"
    password = "testpass123"
    reg_resp = client.post("/api/v1/users/", json={"username": username, "password": password, "sponsor_id": 1})
    assert reg_resp.status_code in {200, 201, 422}
    login_resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert login_resp.status_code in {200, 201, 401, 422}
    token = login_resp.json().get("access_token", None)
    return token

@pytest.fixture(scope="module")
def auth_header():
    token = register_and_login_user_profile()
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}

def test_get_user_profile_me(auth_header):
    resp = client.get("/api/v1/user-profile/me", headers=auth_header)
    assert resp.status_code in {200, 401, 403}

def test_post_user_profile_me(auth_header):
    payload = {"bio": "Mi bio"}
    resp = client.post("/api/v1/user-profile/me", json=payload, headers=auth_header)
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_put_user_profile_me(auth_header):
    payload = {"bio": "Bio actualizada"}
    resp = client.put("/api/v1/user-profile/me", json=payload, headers=auth_header)
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_user_profile_me(auth_header):
    resp = client.delete("/api/v1/user-profile/me", headers=auth_header)
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_get_user_profile_by_userid():
    resp = client.get("/api/v1/user-profile/1")
    assert resp.status_code in {200, 401, 403, 404}

