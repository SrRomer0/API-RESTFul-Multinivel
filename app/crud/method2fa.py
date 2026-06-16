from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import IntegrityError
from app.models.method2fa import Method2FA
from app.schemas.method2fa import Method2FACreate, Method2FAUpdate

async def get_method2fa_by_id(db: AsyncSession, method2fa_id: int):
    result = await db.execute(select(Method2FA).where(Method2FA.id == method2fa_id, Method2FA.enabled == True))
    return result.scalars().first()

async def get_all_methods2fa(db: AsyncSession):
    result = await db.execute(select(Method2FA).where(Method2FA.enabled == True))
    return result.scalars().all()

async def create_method2fa(db: AsyncSession, method: Method2FACreate):
    db_method = Method2FA(**method.dict())
    db.add(db_method)
    try:
        await db.commit()
        await db.refresh(db_method)
        return db_method
    except IntegrityError:
        await db.rollback()
        return None

async def update_method2fa(db: AsyncSession, db_method: Method2FA, method_update: Method2FAUpdate):
    for field, value in method_update.dict(exclude_unset=True).items():
        setattr(db_method, field, value)
    await db.commit()
    await db.refresh(db_method)
    return db_method

async def soft_delete_method2fa(db: AsyncSession, db_method: Method2FA):
    # Soft delete (el Listener en base.py lo convierte a actualización de campos y pone enabled=False)
    await db.delete(db_method)
    await db.commit()
    await db.refresh(db_method)
    return db_method
