from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user_address import UserAddress
from app.schemas.user_address import UserAddressCreate, UserAddressUpdate

async def get_addresses_by_user_id(db: AsyncSession, user_id: int):
    result = await db.execute(select(UserAddress).where(UserAddress.user_id == user_id, UserAddress.deleted_at == None))
    return result.scalars().all()

async def get_address_by_id(db: AsyncSession, address_id: int):
    result = await db.execute(select(UserAddress).where(UserAddress.id == address_id, UserAddress.deleted_at == None))
    return result.scalar_one_or_none()

async def create_user_address(db: AsyncSession, user_id: int, address_in: UserAddressCreate):
    db_address = UserAddress(user_id=user_id, **address_in.dict())
    db.add(db_address)
    await db.commit()
    await db.refresh(db_address)
    return db_address

async def update_user_address(db: AsyncSession, db_address: UserAddress, address_in: UserAddressUpdate):
    for field, value in address_in.dict(exclude_unset=True).items():
        # Avoid setting attributes that are relationships or don't exist
        if hasattr(db_address, field) and field not in ["province", "country"]:
            setattr(db_address, field, value)
    await db.commit()
    await db.refresh(db_address)
    return db_address

async def delete_user_address(db: AsyncSession, db_address: UserAddress):
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_address)
    await db.commit()
    return db_address
