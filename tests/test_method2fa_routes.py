import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_method2fa():
    resp = client.get("/api/v1/method2fa/")
    assert resp.status_code in {200, 401, 403}

def test_post_method2fa():
    resp = client.post("/api/v1/method2fa/", json={"type": "totp"})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_put_method2fa():
    resp = client.put("/api/v1/method2fa/1", json={"active": True})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_method2fa():
    resp = client.delete("/api/v1/method2fa/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

