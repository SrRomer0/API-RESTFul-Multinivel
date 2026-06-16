import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict
import uuid

# --- Pruebas Mocks para la Lógica de Generación de Facturas ---

@pytest.mark.anyio
async def test_generate_invoice_route_unauthorized(client):
    """Un usuario sin token no puede generar facturas."""
    resp = await client.post("/api/v1/invoices/generate/1")
    assert resp.status_code == 401

@pytest.mark.anyio
@patch("app.crud.invoice.generate_invoice_from_order")
async def test_generate_invoice_success(mock_generate, client, admin_auth_headers):
    """
    Simula la correcta generación de una factura a partir de un pedido
    usando Mocks para evitar la complejidad de rellenar 10 tablas de la BD.
    """
    # Configuramos el mock para que devuelva un pseudo-objeto serializable
    class MockInvoice:
        id = 1
        invoice_number = "FAC-2023-00001"
        invoice_type = "standard"
        issue_date = "2023-10-15T00:00:00"
        user_id = 1
        order_id = 99
        total_amount = 120.50
        tax_amount = 20.50
        status = "paid"
        parent_invoice_id = None
        order_return_id = None
        
    mock_generate.return_value = MockInvoice()
    
    resp = await client.post("/api/v1/invoices/generate/99", headers=admin_auth_headers)
    
    # FastApi parsea el MockInvoice a JSON gracias al response_model=InvoiceDetailResponse
    assert resp.status_code == 200
    data = resp.json()
    assert data["invoice_number"] == "FAC-2023-00001"
    assert data["total_amount"] == 120.50
    assert data["invoice_type"] == "standard"
    
@pytest.mark.anyio
@patch("app.crud.invoice.generate_invoice_from_order")
async def test_generate_invoice_not_paid(mock_generate, client, admin_auth_headers):
    """
    Valida que el endpoint captura los ValueError provenientes del CRUD 
    cuando el pedido no está cobrado o no tiene dirección de facturación.
    """
    mock_generate.side_effect = ValueError("El pedido debe tener el estado de pago 'paid'")
    
    resp = await client.post("/api/v1/invoices/generate/44", headers=admin_auth_headers)
    assert resp.status_code == 400
    assert "paid" in resp.json()["detail"]


# --- Pruebas de Lectura ---

@pytest.mark.anyio
async def test_list_invoices_unauthorized(client):
    resp = await client.get("/api/v1/invoices/")
    assert resp.status_code == 401

@pytest.mark.anyio
async def test_list_invoices_admin(client, admin_auth_headers):
    """Un Administrador puede buscar y listar las facturas de la BD."""
    resp = await client.get("/api/v1/invoices/", headers=admin_auth_headers)
    assert resp.status_code == 200
    assert "items" in resp.json()
    
@pytest.mark.anyio
async def test_read_specific_invoice_not_found(client, admin_auth_headers):
    """Leer una factura que no existe devuelve 404."""
    # Usamos un ID exageradamente alto
    resp = await client.get("/api/v1/invoices/99999999", headers=admin_auth_headers)
    assert resp.status_code == 404
