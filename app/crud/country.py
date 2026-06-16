from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func
from app.models.country import Country
from app.schemas.country import CountryCreate, CountryUpdate
from app.schemas.pagination import PaginationParams, PaginatedResponse
from app.core.filters import apply_filters, apply_search, apply_ordering
from sqlalchemy.exc import IntegrityError

# GET libre

async def get_countries(db: AsyncSession, pagination: PaginationParams):
    # Construir la query base
    query = select(Country)
    
    # Aplicar filtros
    query = apply_filters(query, Country, pagination)
    
    # Aplicar búsqueda
    query = apply_search(query, Country, pagination)
    
    # Aplicar ordenamiento
    query = apply_ordering(query, Country, pagination)
    
    # Contar total de registros con los filtros aplicados
    count_query = select(func.count(Country.id))
    count_query = apply_filters(count_query, Country, pagination)
    count_query = apply_search(count_query, Country, pagination)
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    # Obtener los registros paginados
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())
    result = await db.execute(query)
    countries = result.scalars().all()
    
    return PaginatedResponse.create(
        items=countries,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

async def get_country(db: AsyncSession, country_id: int):
    result = await db.execute(select(Country).where(Country.id == country_id))
    return result.scalars().first()

# Métodos restringidos a admin

async def create_country(db: AsyncSession, country: CountryCreate):
    db_country = Country(**country.dict())
    db.add(db_country)
    try:
        await db.commit()
        await db.refresh(db_country)
        return db_country
    except IntegrityError as e:
        print(f"[ERROR][create_country] {e}")
        await db.rollback()
        return None

async def update_country(db: AsyncSession, country_id: int, country: CountryUpdate):
    result = await db.execute(select(Country).where(Country.id == country_id))
    db_country = result.scalars().first()
    if not db_country:
        return None
    for key, value in country.dict(exclude_unset=True).items():
        setattr(db_country, key, value)
    await db.commit()
    await db.refresh(db_country)
    return db_country

async def delete_country(db: AsyncSession, country_id: int):
    result = await db.execute(select(Country).where(Country.id == country_id))
    db_country = result.scalars().first()
    if not db_country:
        return None

    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_country)
    await db.commit()
    return db_country
