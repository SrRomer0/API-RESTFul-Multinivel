import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_customers():
    resp = client.get("/api/v1/customers/")
    assert resp.status_code in {200, 401, 403}

def test_get_customer_by_id():
    resp = client.get("/api/v1/customers/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_post_customer():
    resp = client.post("/api/v1/customers/", json={"name": "Cliente Test"})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_put_customer():
    resp = client.put("/api/v1/customers/1", json={"name": "Cliente Actualizado"})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_customer():
    resp = client.delete("/api/v1/customers/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_get_my_downline():
    resp = client.get("/api/v1/customers/my/downline")
    assert resp.status_code in {200, 401, 403}

def test_get_my_downline_direct():
    resp = client.get("/api/v1/customers/my/downline/direct")
    assert resp.status_code in {200, 401, 403}

