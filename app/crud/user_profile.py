from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.models.user_profile import UserProfile
from app.schemas.user_profile import UserProfileCreate, UserProfileUpdate

async def get_user_profile_by_user_id(db: AsyncSession, user_id: int):
    result = await db.execute(select(UserProfile).where(UserProfile.user_id == user_id, UserProfile.deleted_at == None))
    return result.scalar_one_or_none()

async def create_user_profile(db: AsyncSession, user_id: int, profile_in: UserProfileCreate):
    db_profile = UserProfile(user_id=user_id, **profile_in.dict())
    db.add(db_profile)
    await db.commit()
    await db.refresh(db_profile)
    return db_profile

async def update_user_profile(db: AsyncSession, db_profile: UserProfile, profile_in: UserProfileUpdate):
    for field, value in profile_in.dict(exclude_unset=True).items():
        setattr(db_profile, field, value)
    await db.commit()
    await db.refresh(db_profile)
    return db_profile

async def delete_user_profile(db: AsyncSession, db_profile: UserProfile):
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_profile)
    await db.commit()
    return db_profile
