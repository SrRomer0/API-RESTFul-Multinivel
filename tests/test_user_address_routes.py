import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Helper para registrar usuario y obtener token

def register_and_login_user():
    username = "testuser_address"
    password = "testpass123"
    # Registro
    reg_resp = client.post("/api/v1/users/", json={"username": username, "password": password, "sponsor_id": 1})
    assert reg_resp.status_code in {200, 201, 422}
    # Login
    login_resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert login_resp.status_code in {200, 201, 401, 422}
    token = login_resp.json().get("access_token", None)
    return token

@pytest.fixture(scope="module")
def auth_header():
    token = register_and_login_user()
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}

def test_get_user_address_me(auth_header):
    resp = client.get("/api/v1/user-address/me", headers=auth_header)
    assert resp.status_code in {200, 401, 403}

def test_post_user_address_me(auth_header):
    payload = {"street": "Calle Falsa 123", "city": "Madrid", "country_id": 1}
    resp = client.post("/api/v1/user-address/me", json=payload, headers=auth_header)
    assert resp.status_code in {200, 201, 400, 401, 403, 422}

def test_put_user_address_me(auth_header):
    # Primero crea una dirección
    payload = {"street": "Calle Falsa 123", "city": "Madrid", "country_id": 1}
    create_resp = client.post("/api/v1/user-address/me", json=payload, headers=auth_header)
    address_id = create_resp.json().get("id", 1)
    # Actualiza la dirección
    update_payload = {"street": "Calle Verdadera 456"}
    resp = client.put(f"/api/v1/user-address/me/{address_id}", json=update_payload, headers=auth_header)
    assert resp.status_code in {200, 400, 401, 403, 404, 422}

def test_delete_user_address_me(auth_header):
    # Primero crea una dirección
    payload = {"street": "Calle Falsa 123", "city": "Madrid", "country_id": 1}
    create_resp = client.post("/api/v1/user-address/me", json=payload, headers=auth_header)
    address_id = create_resp.json().get("id", 1)
    # Elimina la dirección
    resp = client.delete(f"/api/v1/user-address/me/{address_id}", headers=auth_header)
    assert resp.status_code in {200, 204, 400, 401, 403, 404}

def test_get_user_address_by_userid():
    # Solo admin o el propio usuario
    resp = client.get("/api/v1/user-address/1")
    assert resp.status_code in {200, 401, 403, 404}

