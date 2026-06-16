from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import SessionLocal
from app.crud.method2fa import (
    get_method2fa_by_id,
    get_all_methods2fa,
    create_method2fa,
    update_method2fa,
    soft_delete_method2fa
)
from app.schemas.method2fa import Method2FACreate, Method2FAUpdate, Method2FAOut
from typing import List
from app.core.security import require_admin

router = APIRouter()

async def get_db():
    async with SessionLocal() as session:
        yield session

@router.get("/", response_model=List[Method2FAOut], dependencies=[Depends(require_admin)], summary="Listar métodos 2FA", description="Devuelve una lista de métodos 2FA activos. Solo accesible por administradores.")
async def list_methods2fa(db: AsyncSession = Depends(get_db)):
    """Lista todos los métodos 2FA activos."""
    return await get_all_methods2fa(db)

@router.post("/", response_model=Method2FAOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)], summary="Crear método 2FA", description="Crea un nuevo método 2FA. Solo accesible por administradores.")
async def create_method2fa_view(method: Method2FACreate, db: AsyncSession = Depends(get_db)):
    """Crea un nuevo método 2FA."""
    db_method = await create_method2fa(db, method)
    if not db_method:
        raise HTTPException(status_code=400, detail="Method2FA already exists")
    return db_method

@router.put("/{method2fa_id}", response_model=Method2FAOut, dependencies=[Depends(require_admin)], summary="Actualizar método 2FA", description="Actualiza un método 2FA por ID. Solo accesible por administradores.")
async def update_method2fa_view(method2fa_id: int, method_update: Method2FAUpdate, db: AsyncSession = Depends(get_db)):
    """Actualiza un método 2FA por su ID."""
    db_method = await get_method2fa_by_id(db, method2fa_id)
    if not db_method:
        raise HTTPException(status_code=404, detail="Method2FA not found")
    return await update_method2fa(db, db_method, method_update)

@router.delete("/{method2fa_id}", response_model=Method2FAOut, dependencies=[Depends(require_admin)], summary="Eliminar método 2FA (soft delete)", description="Elimina lógicamente un método 2FA por ID. Solo accesible por administradores.")
async def delete_method2fa_view(method2fa_id: int, db: AsyncSession = Depends(get_db)):
    """Elimina lógicamente un método 2FA (soft delete) por su ID."""
    db_method = await get_method2fa_by_id(db, method2fa_id)
    if not db_method:
        raise HTTPException(status_code=404, detail="Method2FA not found")
    return await soft_delete_method2fa(db, db_method)
