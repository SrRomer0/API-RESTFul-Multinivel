from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.warehouse import Warehouse, WarehouseWithDetails, WarehouseCreate, WarehouseUpdate
from app.schemas.pagination import PaginatedResponse
from app.crud import warehouse as crud_warehouse
from app.crud import company as crud_company
from app.crud import country as crud_country
from app.crud import province as crud_province

router = APIRouter()

@router.post("/", response_model=Warehouse)
async def create_warehouse(
    *,
    db: AsyncSession = Depends(get_db),
    warehouse_in: WarehouseCreate,
    current_user: User = Depends(get_current_active_user)
) -> Warehouse:
    """
    Crear un nuevo almacén.
    Solo admins pueden crear almacenes.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear almacenes")
    
    # Verificar que la compañía existe
    company = await crud_company.get_company(db, warehouse_in.company_id)
    if not company:
        raise HTTPException(status_code=400, detail="La compañía especificada no existe")
    
    # Verificar que el país existe
    country = await crud_country.get_country(db, warehouse_in.country_id)
    if not country:
        raise HTTPException(status_code=400, detail="El país especificado no existe")
    
    # Verificar que la provincia existe (si se especifica)
    if warehouse_in.province_id:
        province = await crud_province.get_province(db, warehouse_in.province_id)
        if not province:
            raise HTTPException(status_code=400, detail="La provincia especificada no existe")
        # Verificar que la provincia pertenece al país
        if province.country_id != warehouse_in.country_id:
            raise HTTPException(status_code=400, detail="La provincia no pertenece al país especificado")
    
    return await crud_warehouse.create_warehouse(db=db, warehouse=warehouse_in)

@router.get("/", response_model=PaginatedResponse[WarehouseWithDetails])
async def read_warehouses(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: Optional[int] = Query(None, description="Filtrar por ID de compañía"),
    country_id: Optional[int] = Query(None, description="Filtrar por ID de país"),
    province_id: Optional[int] = Query(None, description="Filtrar por ID de provincia"),
    skip: int = Query(0, ge=0, description="Número de registros a omitir"),
    limit: int = Query(50, ge=1, le=100, description="Límite de registros por página"),
    search: Optional[str] = Query(None, description="Búsqueda por nombre, dirección o ciudad"),
    active_only: bool = Query(True, description="Solo almacenes activos"),
    current_user: User = Depends(get_current_active_user)
) -> PaginatedResponse[WarehouseWithDetails]:
    """
    Obtener lista paginada de almacenes.
    Los admins pueden ver todos los almacenes.
    Los customers solo pueden ver almacenes de su compañía.
    """
    # Si no es admin, solo puede ver almacenes de su propia compañía
    if current_user.role != "admin":
        company_id = current_user.company_id
    
    warehouses = await crud_warehouse.get_warehouses(
        db=db, 
        company_id=company_id, 
        country_id=country_id, 
        province_id=province_id,
        skip=skip, 
        limit=limit, 
        search=search,
        active_only=active_only
    )
    total = await crud_warehouse.get_warehouses_count(
        db=db, 
        company_id=company_id, 
        country_id=country_id, 
        province_id=province_id,
        search=search,
        active_only=active_only
    )
    
    return PaginatedResponse.create(
        items=warehouses,
        total=total,
        page=skip // limit + 1,
        page_size=limit
    )

@router.get("/{warehouse_id}", response_model=WarehouseWithDetails)
async def read_warehouse(
    *,
    db: AsyncSession = Depends(get_db),
    warehouse_id: int,
    current_user: User = Depends(get_current_active_user)
) -> WarehouseWithDetails:
    """
    Obtener un almacén por ID.
    Los admins pueden ver cualquier almacén.
    Los customers solo pueden ver almacenes de su compañía.
    """
    warehouse = await crud_warehouse.get_warehouse(db=db, warehouse_id=warehouse_id)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Almacén no encontrado")
    
    # Verificar permisos
    if current_user.role != "admin" and current_user.company_id != warehouse.company_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para ver este almacén")
    
    return warehouse

@router.put("/{warehouse_id}", response_model=Warehouse)
async def update_warehouse(
    *,
    db: AsyncSession = Depends(get_db),
    warehouse_id: int,
    warehouse_in: WarehouseUpdate,
    current_user: User = Depends(get_current_active_user)
) -> Warehouse:
    """
    Actualizar un almacén.
    Solo admins pueden actualizar almacenes.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar almacenes")
    
    # Verificar que el país existe (si se especifica)
    if warehouse_in.country_id:
        country = await crud_country.get_country(db, warehouse_in.country_id)
        if not country:
            raise HTTPException(status_code=400, detail="El país especificado no existe")
    
    # Verificar que la provincia existe y pertenece al país (si se especifica)
    if warehouse_in.province_id:
        province = await crud_province.get_province(db, warehouse_in.province_id)
        if not province:
            raise HTTPException(status_code=400, detail="La provincia especificada no existe")
        
        # Si también se especifica country_id, verificar que coincida
        if warehouse_in.country_id and province.country_id != warehouse_in.country_id:
            raise HTTPException(status_code=400, detail="La provincia no pertenece al país especificado")
    
    warehouse = await crud_warehouse.update_warehouse(db=db, warehouse_id=warehouse_id, warehouse=warehouse_in)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Almacén no encontrado")
    
    return warehouse

@router.delete("/{warehouse_id}")
async def delete_warehouse(
    *,
    db: AsyncSession = Depends(get_db),
    warehouse_id: int,
    current_user: User = Depends(get_current_active_user)
):
    """
    Eliminar un almacén (soft delete).
    Solo admins pueden eliminar almacenes.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para eliminar almacenes")
    
    success = await crud_warehouse.delete_warehouse(db=db, warehouse_id=warehouse_id)
    if not success:
        raise HTTPException(status_code=404, detail="Almacén no encontrado")
    
    return {"message": "Almacén eliminado correctamente"}

@router.get("/default/{company_id}/{country_id}", response_model=WarehouseWithDetails)
async def get_default_warehouse(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: int,
    country_id: int,
    current_user: User = Depends(get_current_active_user)
) -> WarehouseWithDetails:
    """
    Obtener el almacén por defecto para una compañía y país.
    Los admins pueden consultar cualquier combinación.
    Los customers solo pueden consultar su propia compañía.
    """
    if current_user.role != "admin" and current_user.company_id != company_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para consultar esta información")
    
    warehouse = await crud_warehouse.get_default_warehouse(db, company_id, country_id)
    if not warehouse:
        raise HTTPException(
            status_code=404, 
            detail="No se encontró almacén por defecto para esta compañía y país"
        )
    
    return warehouse

@router.get("/by-location/{company_id}/{country_id}")
async def get_warehouses_by_location(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: int,
    country_id: int,
    province_id: Optional[int] = Query(None, description="ID de provincia"),
    city: Optional[str] = Query(None, description="Nombre de ciudad"),
    current_user: User = Depends(get_current_active_user)
):
    """
    Obtener almacenes por ubicación específica.
    Los admins pueden consultar cualquier compañía.
    Los customers solo pueden consultar su propia compañía.
    """
    if current_user.role != "admin" and current_user.company_id != company_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para consultar esta información")
    
    warehouses = await crud_warehouse.get_warehouses_by_location(
        db, company_id, country_id, province_id, city
    )
    
    return {"warehouses": warehouses}
