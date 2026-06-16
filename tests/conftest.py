# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from typing import Dict

from app.main import app
# Asumo que tienes un modelo de usuario y una forma de crear usuarios.
# Esto es un ejemplo, deberás adaptarlo a tu código real.
# from app.models.user import User
# from app.core.security import get_password_hash
# from app.db.session import SessionLocal


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"

@pytest.fixture(scope="function")
async def client() -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.fixture(scope="function")
async def admin_auth_headers(client: AsyncClient) -> Dict[str, str]:
    """
    Fixture para crear un usuario admin y obtener sus headers de autenticación.
    NOTA: Esto es un ejemplo. Necesitarás una forma de crear un usuario
    en tu base de datos de prueba para que esto funcione.
    """
    # 1. (Opcional pero recomendado) Crear un usuario admin en la BD de prueba
    # db = SessionLocal()
    # admin_user = db.query(User).filter(User.email == "admin@test.com").first()
    # if not admin_user:
    #     admin_user = User(
    #         email="admin@test.com",
    #         hashed_password=get_password_hash("testpassword"),
    #         is_superuser=True,
    #     )
    #     db.add(admin_user)
    #     db.commit()
    # db.close()

    # 2. Hacer login para obtener el token
    login_data = {"identifier": "admin@localhost", "password": "Admin1234"}
    resp = await client.post("/api/v1/auth/login", json=login_data)
    assert resp.status_code == 200, f"No se pudo hacer login (admin): {resp.status_code} {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture(scope="function")
async def normal_user_auth_headers(client: AsyncClient) -> Dict[str, str]:
    """
    Fixture para crear/loguear un usuario normal y obtener sus headers.
    Asegúrate de que este usuario exista en tu BD de prueba y no sea superusuario.
    """
    # De nuevo, es ideal si puedes garantizar que este usuario existe en la BD de prueba.
    # Por ejemplo, un usuario con el email "user@test.com" y is_superuser=False.

    login_data = {"identifier": "user@test.com", "password": "testpassword"}
    resp = await client.post("/api/v1/auth/login", json=login_data)
    assert resp.status_code == 200, f"No se pudo hacer login (user): {resp.status_code} {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}