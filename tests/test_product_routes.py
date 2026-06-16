import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

from unittest.mock import AsyncMock, patch
import pytest

from unittest.mock import AsyncMock, patch
import pytest

# --- Tests Reescritos de Productos y Stocks ---

@pytest.mark.anyio
async def test_post_product_unauthorized(client):
    """
    Un usuario sin token (o token normal en un futuro user_client) 
    no puede crear productos (Ruta Admin-Only).
    """
    resp = await client.post("/api/v1/products/", json={"name": "Producto Hacker", "slug": "hacker-1"})
    # Retorna 401 si no mandas Authorization, o 403 si lo mandaras como usuario raso
    assert resp.status_code in {401, 403}

@pytest.mark.anyio
@patch('app.crud.product.adjust_stock')
async def test_adjust_stock_success_admin(mock_adjust, client, admin_auth_headers):
    """
    Verifica que el endpoint rechaza falsos positivos y delega
    correctamente en el CRUD si recibe datos correctos.
    """
    # Mockeamos el objeto stock que devuelve el CRUD
    class MockStock:
        id = 100
        quantity = 50
        
    mock_adjust.return_value = MockStock()
    
    resp = await client.post(
        "/api/v1/products/stock/adjust", 
        json={"product_id": 1, "warehouse_id": 1, "quantity": 10, "type": "add", "reason": "test"},
        headers=admin_auth_headers
    )
    
    assert resp.status_code == 200, "El endpoint admin de adjust_stock debe devolver 200 OK"
    data = resp.json()
    assert data["status"] == "ok"
    assert data["stock_id"] == 100
    assert data["quantity"] == 50

@pytest.mark.anyio
@patch('app.crud.product.adjust_stock')
async def test_adjust_stock_invalid_captures_400(mock_adjust, client, admin_auth_headers):
    """
    Aserta que si el CRUD tira un ValueError (por ejemplo,
    quitar 50 de stock cuando solo quedan 10), el endpoint
    lo caza y retorna un 400 Bad Request en vez de estallar (500).
    """
    mock_adjust.side_effect = ValueError("Stock insuficiente")
    
    resp = await client.post(
        "/api/v1/products/stock/adjust", 
        json={"product_id": 1, "warehouse_id": 1, "quantity": -500, "type": "remove", "reason": "test"},
        headers=admin_auth_headers
    )
    
    assert resp.status_code == 400
    assert "stock insuficiente" in resp.json()["detail"].lower()
    
# (Puedes agregar tests de reserva o importación clonando esta estructura Mock de arriba)

