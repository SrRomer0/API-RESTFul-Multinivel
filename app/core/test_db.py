# app/core/test_db.py
import pytest
import asyncio
from sqlalchemy import text
from app.core.database import engine

@pytest.mark.asyncio
async def test_connection():
    async with engine.begin() as conn:
        await conn.execute(text("SELECT 1"))
    print("¡Conexión exitosa!")
