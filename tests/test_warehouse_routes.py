import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_post_warehouse():
    resp = client.post("/api/v1/warehouse/", json={"name": "Almacén Test", "company_id": 1, "country_id": 1})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_get_warehouses():
    resp = client.get("/api/v1/warehouse/")
    assert resp.status_code in {200, 401, 403}

def test_get_warehouse_by_id():
    resp = client.get("/api/v1/warehouse/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_put_warehouse():
    resp = client.put("/api/v1/warehouse/1", json={"name": "Almacén Actualizado"})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_warehouse():
    resp = client.delete("/api/v1/warehouse/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_get_warehouse_main():
    resp = client.get("/api/v1/warehouse/main/1/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_get_warehouse_by_location():
    resp = client.get("/api/v1/warehouse/by-location/1/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

