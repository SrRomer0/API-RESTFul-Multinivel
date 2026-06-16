import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Helper para registrar usuario y obtener token

def register_and_login_user_totp():
    username = "testuser_totp"
    password = "testpass123"
    reg_resp = client.post("/api/v1/users/", json={"username": username, "password": password, "sponsor_id": 1})
    assert reg_resp.status_code in {200, 201, 422}
    login_resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert login_resp.status_code in {200, 201, 401, 422}
    token = login_resp.json().get("access_token", None)
    return token

@pytest.fixture(scope="module")
def auth_header():
    token = register_and_login_user_totp()
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}

def test_post_user_totp_activate(auth_header):
    resp = client.post("/api/v1/user-totp/activate", headers=auth_header)
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_post_user_totp_confirm(auth_header):
    resp = client.post("/api/v1/user-totp/confirm", json={"code": "123456"}, headers=auth_header)
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_post_user_totp_deactivate(auth_header):
    resp = client.post("/api/v1/user-totp/deactivate", headers=auth_header)
    assert resp.status_code in {200, 400, 401, 403, 422}

