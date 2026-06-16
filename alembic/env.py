from logging.config import fileConfig
import os
from dotenv import load_dotenv
import sys
from urllib.parse import quote_plus
from urllib.parse import quote_plus

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Cargar el .env adecuado según el entorno
env = os.getenv("ENV", "local")
if env == "production":
    load_dotenv(".env.production", override=True)
elif env == "preproduction":
    load_dotenv(".env.preproduction", override=True)
elif env == "dev":
    load_dotenv(".env.dev", override=True)
else:
    # print("ESTE")
    load_dotenv(".env", override=True)  # override=True para sobrescribir variables de entorno existentes


DB_USER = os.getenv("DB_USER", "user")

DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "tfa_db")

# print(DB_USER)
# print(DB_PASSWORD)
# print(DB_HOST)
# print(DB_PORT)
# print(DB_NAME)

# Codificar la contraseña para URL
DB_PASSWORD_ENCODED = quote_plus(DB_PASSWORD)
SQLALCHEMY_URL = f"postgresql://{DB_USER}:{DB_PASSWORD_ENCODED}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# No configurar en el config para evitar problemas de interpolación
# En su lugar, usaremos la URL directamente en las funciones

# Importar los modelos para autogenerar migraciones
from app.core.database import Base
from app.models.user import User
from app.models.method2fa import Method2FA
from app.models.user_totp import UserTOTP

target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = SQLALCHEMY_URL  # Usar nuestra URL directamente
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    from sqlalchemy import create_engine
    
    # Crear el engine directamente con nuestra URL
    connectable = create_engine(SQLALCHEMY_URL, poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
