import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_countries():
    resp = client.get("/api/v1/country/")
    assert resp.status_code in {200, 401, 403}

def test_get_country_by_id():
    resp = client.get("/api/v1/country/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_post_country():
    resp = client.post("/api/v1/country/", json={"name": "España"})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_put_country():
    resp = client.put("/api/v1/country/1", json={"name": "España Actualizada"})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_country():
    resp = client.delete("/api/v1/country/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

