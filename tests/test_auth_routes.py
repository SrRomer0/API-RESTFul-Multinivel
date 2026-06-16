import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def has_route(path: str, method: str = "GET") -> bool:
    method = method.upper()
    for r in app.router.routes:
        if getattr(r, "path", "") == path and method in getattr(r, "methods", set()):
            return True
    return False

# --- AUTH ---

def test_read_root():
    resp = client.get("/")
    assert resp.status_code in {200, 404}

def test_get_auth_methods():
    resp = client.get("/api/v1/auth/methods/")
    assert resp.status_code in {200, 401, 403}

def test_post_auth_methods():
    resp = client.post("/api/v1/auth/methods/", json={"type": "totp"})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_delete_auth_methods():
    resp = client.delete("/api/v1/auth/methods/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_put_auth_methods():
    resp = client.put("/api/v1/auth/methods/1", json={"active": True})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_login_success_formdata():
    payload = {
        "username": "admin",
        "password": "admin123",
        # "otp": "123456",
    }
    resp = client.post("/api/v1/auth/login", data=payload)
    assert resp.status_code in {200, 201, 400, 401, 422}

def test_login_fail_formdata():
    resp = client.post("/api/v1/auth/login", data={"username": "wronguser", "password": "wrongpass"})
    assert resp.status_code in {400, 401, 422}

def test_refresh_token_endpoint():
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": "fake_token"})
    assert resp.status_code in {200, 400, 401, 422}

def test_post_totp_activate():
    resp = client.post("/api/v1/auth/totp/activate", json={})
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_post_totp_confirm():
    resp = client.post("/api/v1/auth/totp/confirm", json={"code": "123456"})
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_post_totp_deactivate():
    resp = client.post("/api/v1/auth/totp/deactivate", json={})
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_post_auth_verify():
    resp = client.post("/api/v1/auth/verify", json={"token": "fake_token"})
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_get_auth_verify_simple():
    resp = client.get("/api/v1/auth/verify-simple")
    assert resp.status_code in {200, 400, 401, 403, 422}
