from fastapi import APIRouter, Depends, Body, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from sqlalchemy.future import select

from app.core.database import get_db
from app.core.security import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    get_current_user,
    verify_token
)
from app.crud.user import get_user_by_username
from app.crud.method2fa import get_method2fa_by_id
from app.models.user import User
from app.models.user_totp import UserTOTP

router = APIRouter()

class LoginRequest(BaseModel):
    identifier: str  # Puede ser username o email
    password: str
    code: str | None = None  # Código TOTP opcional

@router.post("/login", summary="Login de usuario", description="Autentica un usuario y devuelve un JWT si las credenciales son correctas. Si el usuario tiene 2FA activo, requiere al menos un código válido de los métodos activos.", tags=["authentication"])
async def login(login_req: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Autentica un usuario y devuelve un token JWT. Si tiene 2FA activo, valida el campo extra proporcionado contra el método 2FA activo correspondiente."""
    user = await authenticate_user(db, login_req.identifier, login_req.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    # Buscar todos los métodos 2FA activos y confirmados del usuario (solo los que is_active==1)
    result = await db.execute(select(UserTOTP).where(UserTOTP.user_id == user.id, UserTOTP.confirmed == True, UserTOTP.is_active == True))
    user_totps = result.scalars().all()
    # Filtrar solo los métodos 2FA que siguen activos (enabled = True)
    user_totps_activos = []
    for user_totp in user_totps:
        method = await get_method2fa_by_id(db, user_totp.method2fa_id)
        if method and method.enabled:
            user_totps_activos.append((user_totp, method))
    if user_totps_activos:
        validado = False
        for user_totp, method in user_totps_activos:
            login_data = login_req.dict()
            field_name = method.field
            if field_name in login_data and login_data.get(field_name):
                import pyotp
                if method.name.lower() == "google authenticator" or field_name.startswith("code"):
                    if pyotp.TOTP(user_totp.secret).verify(login_data[field_name]):
                        validado = True
                        break
                else:
                    validado = True
                    break
        if not validado:
            raise HTTPException(status_code=401, detail="Debe proporcionar un código válido de al menos uno de los métodos 2FA activos.")
    
    # Crear tokens
    access_token = create_access_token(data={"sub": user.username, "role": user.role})
    refresh_token = create_refresh_token(data={"sub": user.username, "role": user.role})
    
    return {
        "access_token": access_token, 
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": 60 * 60,  # 1 hora en segundos
        # "user": {
        #     "id": user.id,
        #     "username": user.username,
        #     "role": user.role
        # }
    }

@router.post("/refresh", summary="Renovar token de acceso", description="Utiliza un refresh token para obtener un nuevo access token", tags=["authentication"])
async def refresh_token(
    refresh_token: str = Body(..., embed=True),
    db: AsyncSession = Depends(get_db)
):
    """
    Renueva un access token usando un refresh token válido.
    """
    # Verificar que el refresh token sea válido
    payload = verify_token(refresh_token, "refresh")
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido o expirado"
        )
    
    username = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido"
        )
    
    # Verificar que el usuario aún existe y está activo
    user = await get_user_by_username(db, username)
    if user is None or user.is_active != 1:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo"
        )
    
    # Crear nuevos tokens
    new_access_token = create_access_token(data={"sub": user.username, "role": user.role})
    new_refresh_token = create_refresh_token(data={"sub": user.username, "role": user.role})
    
    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": 60 * 60,  # 1 hora en segundos
        # "user": {
        #     "id": user.id,
        #     "username": user.username,
        #     "role": user.role
        # }
    }

@router.post("/verify", summary="Verificar token de acceso", description="Verifica si un token de acceso es válido", tags=["authentication"])
async def verify_token_endpoint(
    token: str = Body(..., embed=True),
    db: AsyncSession = Depends(get_db)
):
    """
    Verifica si un access token es válido y devuelve información del usuario.
    """
    # Verificar el token
    payload = verify_token(token, "access")
    if payload is None:
        return {"valid": False, "message": "Token inválido o expirado"}
    
    username = payload.get("sub")
    if username is None:
        return {"valid": False, "message": "Token inválido"}
    
    # Verificar que el usuario aún existe y está activo
    user = await get_user_by_username(db, username)
    if user is None or user.is_active != 1:
        return {"valid": False, "message": "Usuario no encontrado o inactivo"}
    
    # Token válido
    return {
        "valid": True,
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active
        },
        "expires_at": payload.get("exp")
    }

@router.get("/verify-simple", summary="Verificación simple de token", description="Verifica si el token en el header Authorization es válido (solo true/false)", tags=["authentication"])
async def verify_token_simple(current_user: User = Depends(get_current_user)):
    """
    Endpoint simple que usa el sistema de autenticación existente.
    Si llega aquí, el token es válido.
    """
    return {"valid": True, "username": current_user.username, "role": current_user.role}