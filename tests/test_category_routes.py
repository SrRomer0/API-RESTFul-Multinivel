# tests/test_category_routes.py
import pytest

# Nota: Asumimos que tienes una fixture `client` definida en `tests/conftest.py`
# y que algunas rutas requieren autenticación.

# --- Pruebas para GET /api/v1/categories/ ---

async def test_debug_users(client):
    from app.core.database import SessionLocal
    from app.models.user import User
    from sqlalchemy.future import select
    async with SessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        print(f"\n[DEBUG] Usuarios en BD: {[(u.username, u.email, u.role) for u in users]}")
    assert True

async def test_get_categories_success(client):
    """
    Prueba que un usuario (autenticado, si es necesario) puede obtener la lista de categorías.
    """
    # Si se necesita autenticación, aquí deberías obtener un token y añadirlo a los headers.
    # headers = {"Authorization": "Bearer <token>"}
    # resp = await client.get("/api/v1/categories/", headers=headers)
    resp = await client.get("/api/v1/categories/")
    
    # Asumimos que esta ruta es pública o que el cliente está autenticado
    assert resp.status_code == 200
    # Verificamos que la respuesta tiene la estructura de PaginatedResponse
    data = resp.json()
    assert "items" in data
    assert isinstance(data["items"], list)

# --- Pruebas para POST /api/v1/categories/ ---

async def test_create_category_unauthorized(client):
    """
    Prueba que un usuario sin autenticación no puede crear una categoría.
    """
    resp = await client.post("/api/v1/categories/", json={"name": "Nueva categoría"})
    # El código de estado esperado para "no autenticado" es 401
    assert resp.status_code == 401

async def test_create_category_as_admin_success(client, admin_auth_headers):
    """
    Prueba que un usuario administrador puede crear una categoría.
    """
    # Usar nombres únicos para evitar conflictos con ejecuciones previas
    slug = f"cat-admin-{int(pytest.importorskip('time').time())}"
    category_data = {"name": "Categoría por Admin", "slug": slug}
    resp = await client.post(
        "/api/v1/categories/",
        json=category_data,
        headers=admin_auth_headers
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == category_data["name"]
    assert data["slug"] == category_data["slug"]
    assert "id" in data

async def test_create_category_invalid_data(client, admin_auth_headers):
    """
    Prueba que la API devuelve un error 422 con datos inválidos.
    """
    # Enviamos un JSON vacío, que debería ser inválido
    resp = await client.post(
        "/api/v1/categories/",
        json={},
        headers=admin_auth_headers
    )
    assert resp.status_code == 422 # Unprocessable Entity

# --- Pruebas para DELETE /api/v1/categories/{id} ---

async def test_delete_category_not_found(client, admin_auth_headers):
    """
    Prueba que se devuelve un 404 al intentar borrar una categoría que no existe.
    (Asumiendo que un usuario autenticado está haciendo la petición)
    """
    resp = await client.delete("/api/v1/categories/999999", headers=admin_auth_headers)
    assert resp.status_code == 404

async def test_delete_category_success(client, admin_auth_headers):
    """
    Prueba el ciclo completo: crear y luego borrar una categoría.
    """
    # 1. Crear una categoría para poder borrarla
    slug = f"cat-delete-{int(pytest.importorskip('time').time())}"
    category_data = {"name": "Categoría para Borrar", "slug": slug}
    resp_create = await client.post(
        "/api/v1/categories/",
        json=category_data,
        headers=admin_auth_headers
    )
    assert resp_create.status_code == 201
    category_id = resp_create.json()["id"]

    # 2. Borrar la categoría recién creada
    resp_delete = await client.delete(
        f"/api/v1/categories/{category_id}",
        headers=admin_auth_headers
    )
    # El código de éxito para un DELETE puede ser 200 (con un mensaje) o 204 (sin contenido)
    assert resp_delete.status_code in {200, 204}
