from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import and_, desc, select, func
from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate

async def get_warehouse(db: AsyncSession, warehouse_id: int) -> Optional[Warehouse]:
    """Obtener un almacén por ID"""
    result = await db.execute(
        select(Warehouse)
        .options(
            selectinload(Warehouse.company),
            selectinload(Warehouse.country),
            selectinload(Warehouse.province)
        )
        .filter(
            and_(Warehouse.id == warehouse_id, Warehouse.is_active == True)
        )
    )
    return result.scalar_one_or_none()

async def get_warehouses(
    db: AsyncSession, 
    company_id: Optional[int] = None,
    country_id: Optional[int] = None,
    province_id: Optional[int] = None,
    skip: int = 0, 
    limit: int = 100,
    search: Optional[str] = None,
    active_only: bool = True
) -> List[Warehouse]:
    """Obtener lista de almacenes con filtros"""
    query = select(Warehouse).options(
        selectinload(Warehouse.company),
        selectinload(Warehouse.country),
        selectinload(Warehouse.province)
    )
    
    if company_id:
        query = query.filter(Warehouse.company_id == company_id)
    
    if country_id:
        query = query.filter(Warehouse.country_id == country_id)
        
    if province_id:
        query = query.filter(Warehouse.province_id == province_id)
    
    if active_only:
        query = query.filter(Warehouse.is_active == True)
    
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            Warehouse.name.ilike(search_filter)
            | Warehouse.address.ilike(search_filter)
            | Warehouse.city.ilike(search_filter)
        )
    
    query = query.order_by(desc(Warehouse.created_at)).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()

async def get_warehouses_count(
    db: AsyncSession, 
    company_id: Optional[int] = None,
    country_id: Optional[int] = None,
    province_id: Optional[int] = None,
    search: Optional[str] = None,
    active_only: bool = True
) -> int:
    """Obtener conteo total de almacenes"""
    query = select(func.count(Warehouse.id))
    
    if company_id:
        query = query.filter(Warehouse.company_id == company_id)
    
    if country_id:
        query = query.filter(Warehouse.country_id == country_id)
        
    if province_id:
        query = query.filter(Warehouse.province_id == province_id)
    
    if active_only:
        query = query.filter(Warehouse.is_active == True)
    
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            Warehouse.name.ilike(search_filter)
            | Warehouse.address.ilike(search_filter)
            | Warehouse.city.ilike(search_filter)
        )
    
    result = await db.execute(query)
    return result.scalar()

async def create_warehouse(db: AsyncSession, warehouse: WarehouseCreate) -> Warehouse:
    """Crear un nuevo almacén"""
    # Si se marca como main, desmarcar otros almacenes principales en el mismo país
    if warehouse.is_main:
        await unset_main_warehouses(db, warehouse.company_id, warehouse.country_id)
    
    db_warehouse = Warehouse(**warehouse.dict())
    db.add(db_warehouse)
    await db.commit()
    await db.refresh(db_warehouse)
    return db_warehouse

async def update_warehouse(
    db: AsyncSession, 
    warehouse_id: int, 
    warehouse: WarehouseUpdate
) -> Optional[Warehouse]:
    """Actualizar un almacén existente"""
    db_warehouse = await get_warehouse(db, warehouse_id)
    if not db_warehouse:
        return None
    
    update_data = warehouse.dict(exclude_unset=True)
    
    # Si se marca como main, desmarcar otros almacenes principales en el mismo país
    if update_data.get('is_main') == True:
        await unset_main_warehouses(db, db_warehouse.company_id, db_warehouse.country_id, warehouse_id)
    
    for field, value in update_data.items():
        setattr(db_warehouse, field, value)
    
    await db.commit()
    await db.refresh(db_warehouse)
    return db_warehouse

async def delete_warehouse(db: AsyncSession, warehouse_id: int) -> bool:
    """Eliminar un almacén (soft delete)"""
    db_warehouse = await get_warehouse(db, warehouse_id)
    if not db_warehouse:
        return False
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos y pone is_main=False)
    await db.delete(db_warehouse)
    await db.commit()
    return True

async def get_main_warehouse(
    db: AsyncSession, 
    company_id: int, 
    country_id: int
) -> Optional[Warehouse]:
    """Obtener el almacén principal para una compañía y país"""
    result = await db.execute(
        select(Warehouse).filter(
            and_(
                Warehouse.company_id == company_id,
                Warehouse.country_id == country_id,
                Warehouse.is_main == True,
                Warehouse.is_active == True
            )
        )
    )
    return result.scalar_one_or_none()

async def get_warehouses_by_location(
    db: AsyncSession,
    company_id: int,
    country_id: int,
    province_id: Optional[int] = None,
    city: Optional[str] = None
) -> List[Warehouse]:
    """Obtener almacenes por ubicación específica"""
    query = select(Warehouse).filter(
        and_(
            Warehouse.company_id == company_id,
            Warehouse.country_id == country_id,
            Warehouse.is_active == True
        )
    )
    
    if province_id:
        query = query.filter(Warehouse.province_id == province_id)
    
    if city:
        query = query.filter(Warehouse.city.ilike(f"%{city}%"))
    
    result = await db.execute(query)
    return result.scalars().all()

async def unset_main_warehouses(
    db: AsyncSession, 
    company_id: int, 
    country_id: int, 
    exclude_warehouse_id: Optional[int] = None
):
    """Desmarcar todos los almacenes principales en un país (excepto el especificado)"""
    query = select(Warehouse).filter(
        and_(
            Warehouse.company_id == company_id,
            Warehouse.country_id == country_id,
            Warehouse.is_main == True,
            Warehouse.is_active == True
        )
    )
    
    if exclude_warehouse_id:
        query = query.filter(Warehouse.id != exclude_warehouse_id)
    
    result = await db.execute(query)
    warehouses = result.scalars().all()
    for warehouse in warehouses:
        warehouse.is_main = False
    
    await db.commit()
