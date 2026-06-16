import pytest

# --- Pruebas para POST /api/v1/orders/ (Crear Pedido) ---

async def test_create_order_unauthorized(client):
    """Prueba que un usuario sin token no puede crear un pedido."""
    resp = await client.post("/api/v1/orders/", json={
        "customer_id": 1,
        "items": [{"product_id": 1, "quantity": 1}]
    })
    assert resp.status_code == 401

async def test_create_order_invalid_product(client, normal_user_auth_headers):
    """
    Prueba que si se intenta crear un pedido con un producto inexistente,
    el backend lance un ValueError convertido en 400 Bad Request.
    """
    resp = await client.post(
        "/api/v1/orders/", 
        json={
            "customer_id": 1, # Este campo será sobrescrito por current_user.id por seguridad
            "shipping_address": "Calle Test",
            "items": [{"product_id": 999999, "quantity": 1}]
        },
        headers=normal_user_auth_headers
    )
    assert resp.status_code == 400
    assert "no existe" in resp.json()["detail"].lower()

async def test_create_order_invalid_address_id(client, normal_user_auth_headers):
    """
    Prueba de seguridad: forzar un checkout con un ID de dirección inventado
    para provocar un rechazo de inmutabilidad en la logística.
    """
    resp = await client.post(
        "/api/v1/orders/",
        json={
            "customer_id": 1,
            "shipping_address_id": 99999,
            "billing_address_id": 99999,
            "items": [{"product_id": 1, "quantity": 1}]
        },
        headers=normal_user_auth_headers
    )
    # Como el cliente (id=1) no tiene la direccion 99999 asociada, el CRUD fallará con 400
    assert resp.status_code == 400
    assert "no es válida" in resp.json()["detail"].lower()
    
# --- Fin de adiciones MOCK para protección de Direcciones ---


# --- Pruebas para GET /api/v1/orders/ (Listar Pedidos) ---

async def test_get_orders_as_admin_success(client, admin_auth_headers):
    """Prueba que un administrador puede listar todos los pedidos paginados."""
    resp = await client.get("/api/v1/orders/", headers=admin_auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data

async def test_get_orders_as_user_success(client, normal_user_auth_headers):
    """Prueba que un usuario normal puede listar sus propios pedidos paginados."""
    resp = await client.get("/api/v1/orders/", headers=normal_user_auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data


# --- Pruebas para GET /api/v1/orders/{order_id} (Ver Pedido) ---

async def test_get_order_by_id_not_found(client, admin_auth_headers):
    """Prueba solicitar un pedido que no existe."""
    resp = await client.get("/api/v1/orders/9999999", headers=admin_auth_headers)
    assert resp.status_code == 404

# Nota: Para probar el Forbidden (403) necesitaríamos un pedido real creado por el usuario A,
# e intentar accederlo con el usuario B. Damos por probado 404 en el caso general en test base.


# --- Pruebas para GET /api/v1/orders/customer/{customer_id} ---

async def test_get_customer_orders_forbidden(client, normal_user_auth_headers):
    """
    Prueba que un usuario normal no puede consultar el historial
    concreto de otro ID (ej. ID de usuario 9999).
    """
    resp = await client.get("/api/v1/orders/customer/9999999", headers=normal_user_auth_headers)
    assert resp.status_code == 403

async def test_get_customer_orders_admin_not_found(client, admin_auth_headers):
    """
    Un admin sí tiene permisos para consultar a otro usuario (supera el 403),
    retornará una lista vacía si el usuario no tiene pedidos.
    """
    resp = await client.get("/api/v1/orders/customer/9999999", headers=admin_auth_headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


# --- Pruebas para PATCH /api/v1/orders/{order_id} (Actualizar Pedido) ---

async def test_update_order_as_regular_user_forbidden(client, normal_user_auth_headers):
    """Un usuario normal no debe poder modificar ningún pedido (solo admins)."""
    resp = await client.patch(
        "/api/v1/orders/1", 
        json={"status": "shipped"}, 
        headers=normal_user_auth_headers
    )
    assert resp.status_code == 403

async def test_update_order_not_found_as_admin(client, admin_auth_headers):
    """El admin puede intentar actualizar, pero si el pedido no existe da 404."""
    resp = await client.patch(
        "/api/v1/orders/9999999", 
        json={"status": "shipped"}, 
        headers=admin_auth_headers
    )
    assert resp.status_code == 404


# --- Pruebas para DELETE /api/v1/orders/{order_id} (Cancelar Pedido) ---

async def test_delete_order_not_found(client, admin_auth_headers):
    """Intenta borrar/cancelar un pedido que no existe."""
    resp = await client.delete("/api/v1/orders/9999999", headers=admin_auth_headers)
    assert resp.status_code == 404