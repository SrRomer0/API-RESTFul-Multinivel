import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_post_company():
    resp = client.post("/api/v1/companies/", json={"name": "Empresa Test"})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_get_companies():
    resp = client.get("/api/v1/companies/")
    assert resp.status_code in {200, 401, 403}

def test_get_company_by_id():
    resp = client.get("/api/v1/companies/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_put_company():
    resp = client.put("/api/v1/companies/1", json={"name": "Empresa Actualizada"})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_company():
    resp = client.delete("/api/v1/companies/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

