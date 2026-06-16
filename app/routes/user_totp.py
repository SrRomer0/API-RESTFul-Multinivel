from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import SessionLocal
from app.crud.user_totp import create_user_totp, get_user_totp, confirm_user_totp
from app.schemas.user import UserTOTPOut
import pyotp
import qrcode
import io
from fastapi.responses import StreamingResponse
from app.core.security import get_current_user
from app.models.user import User, UserRole
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(tags=["2FA"])

async def get_db():
    async with SessionLocal() as session:
        yield session

class ActivateTOTPRequest(BaseModel):
    method2fa_id: int

@router.post("/activate", response_class=StreamingResponse, summary="Activar 2FA", description="Genera un secreto y QR para el método 2FA seleccionado para el usuario autenticado.")
async def activate_2fa(
    data: ActivateTOTPRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.crud.user_totp import create_user_totp
    try:
        totp = await create_user_totp(db, current_user.id, data.method2fa_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    # Generar URI para Google Authenticator
    uri = pyotp.totp.TOTP(totp.secret).provisioning_uri(name=f"user{current_user.id}", issuer_name="TFA-API")
    # Generar QR
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    # Puedes devolver el QR como imagen o el secreto como texto
    return StreamingResponse(buf, media_type="image/png")

class ConfirmTOTPRequest(BaseModel):
    method2fa_id: int
    code: str

@router.post("/confirm", summary="Confirmar 2FA", description="Confirma el código del método 2FA seleccionado para el usuario autenticado.")
async def confirm_2fa(
    data: ConfirmTOTPRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.crud.user_totp import confirm_user_totp
    ok = await confirm_user_totp(db, current_user.id, data.method2fa_id, data.code)
    if not ok:
        raise HTTPException(status_code=400, detail="Código inválido o no encontrado")
    return {"ok": True}

class DeactivateTOTPRequest(BaseModel):
    user_id: int
    method_deactivate: int

@router.post("/deactivate", summary="Desactivar método 2FA", description="Desactiva un método 2FA para un usuario. Solo admin.")
async def deactivate_2fa(
    data: DeactivateTOTPRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="Solo un admin puede desactivar métodos 2FA")
    from app.models.user_totp import UserTOTP
    result = await db.execute(
        UserTOTP.__table__.update()
        .where((UserTOTP.user_id == data.user_id) & (UserTOTP.method2fa_id == data.method_deactivate) & (UserTOTP.is_active == True))
        .values(is_active=0, deleted_at=datetime.utcnow(), deleted_by=current_user.username)
    )
    await db.commit()
    return {"ok": True, "detail": "Método 2FA desactivado (soft delete) para el usuario"}
