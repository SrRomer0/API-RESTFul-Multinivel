from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import SessionLocal
from app.core.security import get_current_user
from app.models.user import UserRole
from app.models.user_profile import UserProfile
from app.schemas.user_profile import UserProfileCreate, UserProfileUpdate, UserProfileOut
from app.crud.user_profile import (
    get_user_profile_by_user_id,
    create_user_profile,
    update_user_profile,
    delete_user_profile
)

router = APIRouter()

async def get_db():
    async with SessionLocal() as session:
        yield session

@router.get("/me", response_model=UserProfileOut, summary="Obtener mi perfil", tags=["profile"])
async def get_my_profile(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    profile = await get_user_profile_by_user_id(db, current_user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    return profile

@router.post("/me", response_model=UserProfileOut, summary="Crear mi perfil", tags=["profile"])
async def create_my_profile(profile_in: UserProfileCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    profile = await get_user_profile_by_user_id(db, current_user.id)
    if profile:
        raise HTTPException(status_code=400, detail="Ya tienes un perfil")
    return await create_user_profile(db, current_user.id, profile_in)

@router.put("/me", response_model=UserProfileOut, summary="Actualizar mi perfil", tags=["profile"])
async def update_my_profile(profile_in: UserProfileUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    profile = await get_user_profile_by_user_id(db, current_user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    return await update_user_profile(db, profile, profile_in)

@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar mi perfil", tags=["profile"])
async def delete_my_profile(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    profile = await get_user_profile_by_user_id(db, current_user.id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    await delete_user_profile(db, profile)
    return None

@router.get("/{user_id}", response_model=UserProfileOut, summary="Obtener perfil de usuario", tags=["profile"])
async def get_profile(user_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    profile = await get_user_profile_by_user_id(db, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    return profile

@router.put("/{user_id}", response_model=UserProfileOut, summary="Actualizar perfil de usuario", tags=["profile"])
async def update_profile(user_id: int, profile_in: UserProfileUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    profile = await get_user_profile_by_user_id(db, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    return await update_user_profile(db, profile, profile_in)

@router.post("/{user_id}", response_model=UserProfileOut, summary="Crear perfil de usuario (Admin)", tags=["profile"])
async def create_profile_for_user(
    user_id: int, 
    profile_in: UserProfileCreate, 
    db: AsyncSession = Depends(get_db), 
    current_user=Depends(get_current_user)
):
    """
    Permite a un administrador crear un perfil para otro usuario.
    """
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    # Verificar si ya existe el perfil
    profile = await get_user_profile_by_user_id(db, user_id)
    if profile:
        raise HTTPException(status_code=400, detail="El usuario ya tiene un perfil")

    return await create_user_profile(db, user_id, profile_in)

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar perfil de usuario", tags=["profile"])
async def delete_profile(user_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    profile = await get_user_profile_by_user_id(db, user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Perfil no encontrado")
    await delete_user_profile(db, profile)
    return None
