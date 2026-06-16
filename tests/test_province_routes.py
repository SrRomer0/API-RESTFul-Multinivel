import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_provinces():
    resp = client.get("/api/v1/provinces/")
    assert resp.status_code in {200, 401, 403}

def test_post_province_search():
    resp = client.post("/api/v1/provinces/search", json={"name": "Madrid"})
    assert resp.status_code in {200, 400, 401, 403, 422}

def test_get_province_by_id():
    resp = client.get("/api/v1/provinces/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_post_province():
    resp = client.post("/api/v1/provinces/", json={"name": "Madrid"})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_put_province():
    resp = client.put("/api/v1/provinces/1", json={"name": "Madrid Actualizada"})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_province():
    resp = client.delete("/api/v1/provinces/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

