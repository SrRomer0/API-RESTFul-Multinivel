import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

# Cargar variables de entorno según el entorno de ejecución
ENV = os.getenv("ENV", "local")
if ENV == "production":
    load_dotenv(".env.production", override=True)
elif ENV == "preproduction":
    load_dotenv(".env.preproduction", override=True)
elif ENV == "dev":
    load_dotenv(".env.dev", override=True)
else:
    load_dotenv(".env", override=True)

DB_USER = os.getenv("DB_USER", "user")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "tfa_db")
# print(DB_NAME)
DATABASE_URL = f"postgresql+asyncpg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

from sqlalchemy.pool import NullPool

# Crear el engine asíncrono
if ENV == "dev":
    # NullPool deshabilita el pooling, lo cual es más seguro para tests asíncronos
    # para evitar errores de "another operation is in progress"
    engine = create_async_engine(DATABASE_URL, echo=True, poolclass=NullPool)
else:
    engine = create_async_engine(DATABASE_URL, echo=True)

# Crear el SessionLocal asíncrono
SessionLocal = sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

# Declarative Base
Base = declarative_base()

# ✅ Este es el que debes usar como Depends en tus rutas
async def get_db() -> AsyncSession:
    async with SessionLocal() as session:
        yield session
