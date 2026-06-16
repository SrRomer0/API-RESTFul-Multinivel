import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.core.database import get_db  # ✅ Uso correcto de la dependencia async

# Clave secreta y configuración del token
SECRET_KEY = os.getenv("SECRET_KEY", "supersecretkey")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
REFRESH_TOKEN_EXPIRE_DAYS = 7  # Refresh token dura 7 días

# Contexto de hashing con bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Sistema de autenticación por token OAuth2
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/login")

# Función para hashear contraseñas
def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

# Función para verificar contraseñas
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

# Función para autenticar usuario por nombre de usuario y contraseña
async def authenticate_user(db: AsyncSession, identifier: str, password: str) -> Optional[User]:
    from app.crud.user import get_user_by_login_identifier
    user = await get_user_by_login_identifier(db, identifier)
    print("Usuario encontrado:", user.username if user else None)
    if not user:
        print("[FAILED] Usuario no existe")
        return None

    print("Password en texto:", password)
    print("Password hasheado:", user.hashed_password)

    try:
        resultado = verify_password(password, user.hashed_password)
        print("¿Contraseña válida?:", resultado)
    except Exception as e:
        print(f"[FAILED] Error al verificar contraseña: {e}")
        return None

    if not resultado:
        print("[FAILED] Contraseña incorrecta")
        return None

    print("[SUCCESS] Usuario autenticado correctamente")
    return user

# Generación del token JWT
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Generación del refresh token JWT
def create_refresh_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Verificar token JWT (access o refresh)
def verify_token(token: str, token_type: str = "access") -> Optional[dict]:
    """
    Verifica un token JWT y devuelve el payload si es válido.
    Args:
        token: El token JWT a verificar
        token_type: Tipo de token esperado ("access" o "refresh")
    Returns:
        dict: Payload del token si es válido, None si no es válido
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # Verificar que el tipo de token sea el esperado
        if payload.get("type") != token_type:
            return None
        return payload
    except JWTError:
        return None

# Obtener el usuario actual desde el token
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No se pudieron validar las credenciales",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = verify_token(token, "access")
    if payload is None:
        raise credentials_exception
    
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception

    from app.crud.user import get_user_by_username
    user = await get_user_by_username(db, username)
    if user is None:
        raise credentials_exception

    # Guardamos el ID del usuario en el contexto global para SoftDeleteMixin
    from app.core.context import current_user_id
    current_user_id.set(user.id)

    return user

# Verificar si un token es válido sin obtener el usuario
def is_token_valid(token: str, token_type: str = "access") -> bool:
    """
    Verifica si un token es válido sin hacer consultas a la base de datos.
    Args:
        token: El token JWT a verificar
        token_type: Tipo de token ("access" o "refresh")
    Returns:
        bool: True si el token es válido, False si no
    """
    return verify_token(token, token_type) is not None

async def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin privileges required")
    return user

# Alias para compatibilidad
async def get_current_active_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Alias de get_current_user para compatibilidad"""
    return await get_current_user(token, db)


# Dependencia opcional: devuelve el usuario si hay token válido, o None si no hay token
from fastapi.security import OAuth2PasswordBearer
from fastapi import Request

oauth2_scheme_optional = OAuth2PasswordBearer(tokenUrl="/login", auto_error=False)

async def get_optional_user(
    token: Optional[str] = Depends(oauth2_scheme_optional),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """
    Igual que get_current_user pero NO lanza 401 si no hay token.
    Devuelve None para usuarios anónimos.
    """
    if not token:
        return None
    try:
        return await get_current_user(token, db)
    except HTTPException:
        return None
