from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, text, update
from sqlalchemy.orm import selectinload
from app.models.province import Province
from app.models.country import Country
from app.schemas.province import ProvinceCreate, ProvinceUpdate
from app.schemas.pagination import PaginationParams, PaginatedResponse, FilterParam
from app.core.filters import apply_filters, apply_search, apply_ordering
from sqlalchemy.exc import IntegrityError

# GET libre

async def get_provinces(db: AsyncSession, pagination: PaginationParams, include_inactive: bool = False):
    # Definir los modelos relacionados que se pueden usar en filtros
    related_models = {
        "country_name": Country.name,
        "country": Country,
    }
    
    # Filtro para excluir inactivos a menos que se indique lo contrario
    if not include_inactive:
        if not hasattr(pagination, 'filters'):
            pagination.filters = []
        pagination.filters.append(FilterParam(field="state", value=1, operator="eq"))
    
    # Query base para contar con JOIN para poder aplicar filtros correctamente
    count_query = select(func.count(Province.id)).select_from(
        Province.__table__.join(Country.__table__, Province.country_id == Country.id)
    )
    
    # Aplicar filtros y búsqueda al conteo también
    count_query = apply_filters(count_query, Province, pagination, related_models)
    count_query = apply_search(count_query, Province, pagination, related_models)
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    # Query principal con join, seleccionando columnas explícitamente para evitar el error de 'is_active'
    query = select(
        Province.id,
        Province.name,
        Province.state,
        Province.iva1,
        Province.iva2,
        Province.iva3,
        Province.irpf,
        Province.iva_commissions,
        Province.abbreviation_iva,
        Province.abbreviation_irpf,
        Province.country_id,
        Country.name.label('country_name')
    ).join(Country, Province.country_id == Country.id)
    
    # Aplicar filtros, búsqueda y ordenamiento
    query = apply_filters(query, Province, pagination, related_models)
    query = apply_search(query, Province, pagination, related_models)
    query = apply_ordering(query, Province, pagination, related_models)
    
    # Aplicar paginación
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    
    result = await db.execute(query)
    
    # Procesar los resultados para incluir country_name
    provinces_with_country = []
    for row in result:
        province_dict = {
            "id": row.id,
            "name": row.name,
            "state": row.state,
            "iva1": row.iva1,
            "iva2": row.iva2,
            "iva3": row.iva3,
            "irpf": row.irpf,
            "iva_commissions": row.iva_commissions,
            "abbreviation_iva": row.abbreviation_iva,
            "abbreviation_irpf": row.abbreviation_irpf,
            "country_id": row.country_id,
            "country_name": row.country_name
        }
        provinces_with_country.append(province_dict)
    
    return PaginatedResponse.create(
        items=provinces_with_country,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

async def get_province(db: AsyncSession, province_id: int):
    result = await db.execute(
        select(
            Province.id,
            Province.name,
            Province.state,
            Province.iva1,
            Province.iva2,
            Province.iva3,
            Province.irpf,
            Province.iva_commissions,
            Province.abbreviation_iva,
            Province.abbreviation_irpf,
            Province.country_id,
            Country.name.label('country_name')
        )
        .join(Country, Province.country_id == Country.id)
        .where(Province.id == province_id)
    )
    row = result.first()
    if not row:
        return None
    
    province_dict = {
        "id": row.id,
        "name": row.name,
        "state": row.state,
        "iva1": row.iva1,
        "iva2": row.iva2,
        "iva3": row.iva3,
        "irpf": row.irpf,
        "iva_commissions": row.iva_commissions,
        "abbreviation_iva": row.abbreviation_iva,
        "abbreviation_irpf": row.abbreviation_irpf,
        "country_id": row.country_id,
        "country_name": row.country_name
    }
    return province_dict

# Métodos restringidos a admin

async def create_province(db: AsyncSession, province: ProvinceCreate):
    # Verificar si el país existe
    country = await db.get(Country, province.country_id)
    if not country:
        print(f"[ERROR] El país con ID {province.country_id} no existe.")
        return None

    # Verificar si ya existe una provincia con el mismo nombre en ese país (insensible a mayúsculas)
    existing_province_query = await db.execute(
        select(Province).where(
            func.lower(Province.name) == func.lower(province.name),
            Province.country_id == province.country_id
        )
    )
    if existing_province_query.scalar_one_or_none():
        print(f"[ERROR] Ya existe una provincia con el nombre '{province.name}' en el país '{country.name}'.")
        return None

    db_province = Province(**province.dict())
    db.add(db_province)
    try:
        await db.commit()
        await db.refresh(db_province)
        return db_province
    except IntegrityError as e:
        await db.rollback()
        print(f"[ERROR] Error de integridad al crear la provincia: {e}")
        return None

async def update_province(db: AsyncSession, province_id: int, province: ProvinceUpdate):
    # Primero, verificar que la provincia existe sin cargar el objeto completo
    exists_query = select(select(Province.id).where(Province.id == province_id).exists())
    result = await db.execute(exists_query)
    if not result.scalar_one():
        return None

    update_data = province.dict(exclude_unset=True)
    if not update_data:
        return await get_province(db, province_id)

    # Construir y ejecutar la sentencia de actualización directamente
    stmt = (
        update(Province)
        .where(Province.id == province_id)
        .values(**update_data)
    )
    await db.execute(stmt)
    await db.commit()

    # Devolver la representación actualizada de la provincia
    return await get_province(db, province_id)

async def delete_province(db: AsyncSession, province_id: int, user_id: int = None):
    # Obtener la provincia
    db_province = await get_province(db, province_id)
    if not db_province:
        return None
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos y pone state=0)
    await db.delete(db_province)
    await db.commit()
    
    # Devolver la provincia (ahora inactiva)
    return db_province
