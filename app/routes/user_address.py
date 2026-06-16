from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import SessionLocal
from app.core.security import get_current_user
from app.models.user import UserRole
from app.models.user_address import UserAddress
from app.schemas.user_address import UserAddressCreate, UserAddressUpdate, UserAddressOut
from app.crud.user_address import (
    get_addresses_by_user_id,
    get_address_by_id,
    create_user_address,
    update_user_address,
    delete_user_address
)

router = APIRouter()

async def get_db():
    async with SessionLocal() as session:
        yield session

@router.get("/me", response_model=list[UserAddressOut], summary="Listar mis direcciones", tags=["addresses"])
async def get_my_addresses(db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    return await get_addresses_by_user_id(db, current_user.id)

@router.post("/me", response_model=UserAddressOut, summary="Crear dirección", tags=["addresses"])
async def create_my_address(address_in: UserAddressCreate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    return await create_user_address(db, current_user.id, address_in)

@router.put("/me/{address_id}", response_model=UserAddressOut, summary="Actualizar dirección", tags=["addresses"])
async def update_my_address(address_id: int, address_in: UserAddressUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    address = await get_address_by_id(db, address_id)
    if not address or address.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Dirección no encontrada")
    return await update_user_address(db, address, address_in)

@router.delete("/me/{address_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar dirección", tags=["addresses"])
async def delete_my_address(address_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    address = await get_address_by_id(db, address_id)
    if not address or address.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Dirección no encontrada")
    await delete_user_address(db, address)
    return None

@router.get("/{user_id}", response_model=list[UserAddressOut], summary="Listar direcciones de usuario", tags=["addresses"])
async def get_addresses_user(user_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    return await get_addresses_by_user_id(db, user_id)

@router.post("/{user_id}", response_model=UserAddressOut, summary="Crear dirección para usuario (Admin)", tags=["addresses"])
async def create_address_for_user(
    user_id: int, 
    address_in: UserAddressCreate, 
    db: AsyncSession = Depends(get_db), 
    current_user=Depends(get_current_user)
):
    """
    Permite a un administrador crear una dirección para otro usuario.
    """
    if current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    # Verificamos que el usuario exista (opcional pero recomendado, aunque la FK fallaría si no)
    # user = await get_user(db, user_id)
    # if not user: raise HTTPException(404, "Usuario no encontrado")

    return await create_user_address(db, user_id, address_in)

@router.put("/{user_id}/{address_id}", response_model=UserAddressOut, summary="Actualizar dirección de usuario", tags=["addresses"])
async def update_address_user(user_id: int, address_id: int, address_in: UserAddressUpdate, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    address = await get_address_by_id(db, address_id)
    if not address or address.user_id != user_id:
        raise HTTPException(status_code=404, detail="Dirección no encontrada")
    return await update_user_address(db, address, address_in)

@router.delete("/{user_id}/{address_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar dirección de usuario", tags=["addresses"])
async def delete_address_user(user_id: int, address_id: int, db: AsyncSession = Depends(get_db), current_user=Depends(get_current_user)):
    if current_user.id != user_id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="No autorizado")
    address = await get_address_by_id(db, address_id)
    if not address or address.user_id != user_id:
        raise HTTPException(status_code=404, detail="Dirección no encontrada")
    await delete_user_address(db, address)
    return None
