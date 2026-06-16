import pyotp
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user_totp import UserTOTP
from app.models.user import User
from app.models.method2fa import Method2FA

async def create_user_totp(db: AsyncSession, user_id: int, method2fa_id: int) -> UserTOTP:
    # Verificar que el método está activo
    method = await db.execute(select(Method2FA).where(Method2FA.id == method2fa_id, Method2FA.enabled == True))
    method = method.scalars().first()
    if not method:
        raise ValueError("Método 2FA no activo o no existe")
    secret = pyotp.random_base32()
    totp = UserTOTP(user_id=user_id, method2fa_id=method2fa_id, secret=secret, confirmed=False)
    db.add(totp)
    await db.commit()
    await db.refresh(totp)
    return totp

async def get_user_totp(db: AsyncSession, user_id: int, method2fa_id: int) -> UserTOTP:
    result = await db.execute(select(UserTOTP).where(UserTOTP.user_id == user_id, UserTOTP.method2fa_id == method2fa_id))
    return result.scalars().first()

async def confirm_user_totp(db: AsyncSession, user_id: int, method2fa_id: int, code: str) -> bool:
    import pyotp
    totp = await get_user_totp(db, user_id, method2fa_id)
    if not totp:
        print("[2FA] No se encontró el secreto para el usuario", user_id)
        return False
    print(f"[2FA] Secreto en BD: {totp.secret}")
    print(f"[2FA] Código recibido: {code}")
    print(f"[2FA] Código válido actual: {pyotp.TOTP(totp.secret).now()}")
    print(f"[2FA] ¿Verifica?: {pyotp.TOTP(totp.secret).verify(code)}")
    if pyotp.TOTP(totp.secret).verify(code):
        totp.confirmed = True
        await db.commit()
        await db.refresh(totp)
        return True
    return False

async def deactivate_user_2fa(db: AsyncSession, user_id: int, method2fa_id: int) -> bool:
    result = await db.execute(select(UserTOTP).where(UserTOTP.user_id == user_id, UserTOTP.method2fa_id == method2fa_id))
    totp = result.scalars().first()
    if not totp:
        return False
    totp.confirmed = False
    await db.commit()
    await db.refresh(totp)
    return True
