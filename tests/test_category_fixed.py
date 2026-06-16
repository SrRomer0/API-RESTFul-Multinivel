# tests/test_category_fixed.py
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import status
import uuid

# Asumimos que 'app' es tu aplicación FastAPI importable.
# Si la instancia se llama de otra forma o está en otro lugar, ajústalo.
from app.main import app

# --- Fixtures de Prueba ---
# Usaremos fixtures para preparar el entorno de cada prueba,
# como obtener tokens de autenticación o crear datos en la BD.

@pytest.fixture(scope="module")
async def async_client():
    """Crea un cliente HTTP asíncrono para toda la sesión de pruebas."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
        yield client

@pytest.fixture(scope="module")
async def admin_auth_headers(async_client: AsyncClient):
    """
    Obtiene un token de autenticación para un usuario administrador.
    NOTA: Ajusta las credenciales a las de tu usuario de prueba admin.
    """
    try:
        response = await async_client.post("/api/v1/auth/login", json={
            "identifier": "admin@localhost",
            "password": "Admin1234"
        })
        response.raise_for_status()
        token = response.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    except Exception as e:
        print(f"Error login: {e}")
        pytest.fail(f"No se pudo iniciar sesión como admin. Error: {e}")

@pytest.fixture(scope="module")
async def user_auth_headers(async_client: AsyncClient):
    """
    Obtiene un token para un usuario normal.
    NOTA: Asume que tienes un usuario de prueba normal.
    """
    # Aquí deberías crear o usar un usuario normal. Por simplicidad,
    # si no tienes uno, puedes omitir las pruebas que lo usan o crearlo.
    # Por ahora, devolvemos un header vacío para que las pruebas de permisos fallen como se espera.
    # Reemplaza esto con una lógica de login similar a la del admin si tienes un usuario de prueba.
    return {}


@pytest.fixture
async def temp_category(async_client: AsyncClient, admin_auth_headers: dict):
    """
    Crea una categoría temporal para pruebas de actualización/eliminación
    y la elimina al final.
    """
    unique_name = f"Temp Category {uuid.uuid4()}"
    unique_slug = f"temp-cat-{uuid.uuid4()}"
    
    # Crear categoría
    response = await async_client.post(
        "/api/v1/categories/",
        json={"name": unique_name, "slug": unique_slug, "is_active": True, "is_visible": True},
        headers=admin_auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    category_data = response.json()
    
    yield category_data
    
    # Limpieza: eliminar la categoría después de la prueba
    await async_client.delete(f"/api/v1/categories/{category_data['id']}", headers=admin_auth_headers)


# --- Tests Mejorados ---

@pytest.mark.anyio
async def test_create_category_as_admin(async_client: AsyncClient, admin_auth_headers: dict):
    """
    Prueba que un administrador PUEDE crear una categoría.
    """
    unique_name = f"New Category {uuid.uuid4()}"
    unique_slug = f"new-cat-{uuid.uuid4()}"
    
    response = await async_client.post(
        "/api/v1/categories/",
        json={"name": unique_name, "slug": unique_slug},
        headers=admin_auth_headers
    )
    
    # 1. Verificar el código de estado
    assert response.status_code == status.HTTP_201_CREATED
    
    # 2. Verificar el contenido de la respuesta
    data = response.json()
    assert data["name"] == unique_name
    assert data["slug"] == unique_slug
    assert "id" in data

@pytest.mark.anyio
async def test_create_category_as_user_fails(async_client: AsyncClient, user_auth_headers: dict):
    """
    Prueba que un usuario normal NO PUEDE crear una categoría.
    """
    response = await async_client.post(
        "/api/v1/categories/",
        json={"name": "Unauthorized Category", "slug": "unauthorized-cat"},
        headers=user_auth_headers  # Usamos headers de usuario normal (o sin autenticar)
    )
    # El endpoint requiere autenticación, por lo que un usuario no logueado recibirá 401
    # Un usuario logueado pero sin rol de admin debería recibir 403
    assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

@pytest.mark.anyio
async def test_delete_category_as_admin(async_client: AsyncClient, admin_auth_headers: dict):
    """
    Prueba que un admin PUEDE eliminar una categoría.
    Crea una categoría propia para no depender de otros datos.
    """
    # Crear una categoría para esta prueba específica
    cat_name = f"To Delete {uuid.uuid4()}"
    cat_slug = f"to-delete-{uuid.uuid4()}"
    response = await async_client.post(
        "/api/v1/categories/",
        json={"name": cat_name, "slug": cat_slug},
        headers=admin_auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    category_id = response.json()["id"]

    # Eliminarla
    delete_response = await async_client.delete(
        f"/api/v1/categories/{category_id}",
        headers=admin_auth_headers
    )
    assert delete_response.status_code == status.HTTP_200_OK
    assert delete_response.json()["message"] == "Categoría eliminada correctamente"

    # Verificar que ya no se puede obtener (o que está inactiva, si es soft delete)
    get_response = await async_client.get(f"/api/v1/categories/{category_id}")
    assert get_response.status_code == status.HTTP_404_NOT_FOUND

@pytest.mark.anyio
async def test_get_public_category_visibility(async_client: AsyncClient, admin_auth_headers: dict):
    """
    Prueba que las categorías inactivas o no visibles no son accesibles públicamente.
    """
    # Crear una categoría inactiva
    cat_name = f"Inactive Cat {uuid.uuid4()}"
    cat_slug = f"inactive-cat-{uuid.uuid4()}"
    response = await async_client.post(
        "/api/v1/categories/",
        json={"name": cat_name, "slug": cat_slug, "is_active": False, "is_visible": False},
        headers=admin_auth_headers
    )
    assert response.status_code == status.HTTP_201_CREATED
    category_id = response.json()["id"]

    # 1. Probar que un usuario público NO PUEDE verla por ID
    public_response_id = await async_client.get(f"/api/v1/categories/{category_id}")
    assert public_response_id.status_code == status.HTTP_404_NOT_FOUND

    # 2. Probar que un usuario público NO PUEDE verla por slug
    public_response_slug = await async_client.get(f"/api/v1/categories/slug/{cat_slug}")
    assert public_response_slug.status_code == status.HTTP_404_NOT_FOUND

    # 3. Probar que NO aparece en la lista pública
    list_response = await async_client.get("/api/v1/categories/")
    assert list_response.status_code == status.HTTP_200_OK
    for item in list_response.json()["items"]:
        assert item["id"] != category_id

    # Limpieza
    await async_client.delete(f"/api/v1/categories/{category_id}", headers=admin_auth_headers)

@pytest.mark.anyio
async def test_update_category_not_found(async_client: AsyncClient, admin_auth_headers: dict):
    """
    Prueba que actualizar una categoría que no existe devuelve 404.
    """
    response = await async_client.put(
        "/api/v1/categories/999999", # ID que probablemente no existe
        json={"name": "No importa"},
        headers=admin_auth_headers
    )
    assert response.status_code == status.HTTP_404_NOT_FOUND
