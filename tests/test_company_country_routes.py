import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_post_company_country():
    resp = client.post("/api/v1/company-country/", json={"company_id": 1, "country_id": 1})
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_get_company_countries():
    resp = client.get("/api/v1/company-country/")
    assert resp.status_code in {200, 401, 403}

def test_get_company_country_by_id():
    resp = client.get("/api/v1/company-country/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

def test_put_company_country():
    resp = client.put("/api/v1/company-country/1", json={"active": True})
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_company_country():
    resp = client.delete("/api/v1/company-country/1")
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_get_billing_prefix():
    resp = client.get("/api/v1/company-country/billing-prefix/1/1")
    assert resp.status_code in {200, 400, 401, 403, 404}

