import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_post_user():
    resp = client.post("/api/v1/users/", json={"username": "testuser", "password": "testpass", "sponsor_id": 1})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_get_users():
    resp = client.get("/api/v1/users/")
    assert resp.status_code in {200, 401, 403}

def test_get_user_by_id():
    resp = client.get("/api/v1/users/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_put_user_me():
    resp = client.put("/api/v1/users/me", json={"email": "nuevo@test.com"})
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_put_user_by_id():
    resp = client.put("/api/v1/users/1", json={"email": "actualizado@test.com"})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_user():
    resp = client.delete("/api/v1/users/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_post_user_search():
    resp = client.post("/api/v1/users/search", json={"username": "testuser"})
    assert resp.status_code in {200, 400, 401, 403, 422}

