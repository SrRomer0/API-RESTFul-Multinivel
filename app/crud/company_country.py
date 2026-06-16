from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import and_, desc, select, func
from app.models.company_country import CompanyCountry
from app.schemas.company_country import CompanyCountryCreate, CompanyCountryUpdate

async def get_company_country(db: AsyncSession, company_country_id: int) -> Optional[CompanyCountry]:
    """Obtener una configuración de país por ID"""
    result = await db.execute(
        select(CompanyCountry)
        .options(
            selectinload(CompanyCountry.company),
            selectinload(CompanyCountry.country)
        )
        .filter(CompanyCountry.id == company_country_id)
    )
    return result.scalar_one_or_none()

async def get_company_countries(
    db: AsyncSession, 
    company_id: Optional[int] = None,
    country_id: Optional[int] = None,
    skip: int = 0, 
    limit: int = 100
) -> List[CompanyCountry]:
    """Obtener lista de configuraciones de países"""
    query = select(CompanyCountry).options(
        selectinload(CompanyCountry.company),
        selectinload(CompanyCountry.country)
    )
    
    if company_id:
        query = query.filter(CompanyCountry.company_id == company_id)
    
    if country_id:
        query = query.filter(CompanyCountry.country_id == country_id)
    
    # Removemos el filtro de is_active para mostrar todos los registros
    query = query.order_by(
        desc(CompanyCountry.created_at)
    ).offset(skip).limit(limit)
    
    result = await db.execute(query)
    return result.scalars().all()

async def get_company_countries_count(
    db: AsyncSession, 
    company_id: Optional[int] = None,
    country_id: Optional[int] = None
) -> int:
    """Obtener conteo total de configuraciones de países"""
    query = select(func.count(CompanyCountry.id))
    
    if company_id:
        query = query.filter(CompanyCountry.company_id == company_id)
    
    if country_id:
        query = query.filter(CompanyCountry.country_id == country_id)
    
    # Removemos el filtro de is_active para contar todos los registros
    result = await db.execute(query)
    return result.scalar()

async def create_company_country(db: AsyncSession, company_country: CompanyCountryCreate) -> CompanyCountry:
    """Crear una nueva configuración de país"""
    db_company_country = CompanyCountry(**company_country.dict())
    db.add(db_company_country)
    await db.commit()
    await db.refresh(db_company_country)
    
    # Cargar las relaciones
    result = await db.execute(
        select(CompanyCountry)
        .options(
            selectinload(CompanyCountry.company),
            selectinload(CompanyCountry.country)
        )
        .filter(CompanyCountry.id == db_company_country.id)
    )
    return result.scalar_one()

async def update_company_country(
    db: AsyncSession, 
    company_country_id: int, 
    company_country: CompanyCountryUpdate
) -> Optional[CompanyCountry]:
    """Actualizar una configuración de país existente"""
    db_company_country = await get_company_country(db, company_country_id)
    if not db_company_country:
        return None
    
    update_data = company_country.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_company_country, field, value)
    
    await db.commit()
    
    # Recargar con relaciones
    result = await db.execute(
        select(CompanyCountry)
        .options(
            selectinload(CompanyCountry.company),
            selectinload(CompanyCountry.country)
        )
        .filter(CompanyCountry.id == company_country_id)
    )
    return result.scalar_one()

async def delete_company_country(db: AsyncSession, company_country_id: int) -> bool:
    """Eliminar una configuración de país"""
    db_company_country = await get_company_country(db, company_country_id)
    if not db_company_country:
        return False
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_company_country)
    await db.commit()
    return True

async def get_company_country_by_combination(
    db: AsyncSession, 
    company_id: int, 
    country_id: int
) -> Optional[CompanyCountry]:
    """Obtener configuración por combinación de compañía y país"""
    result = await db.execute(
        select(CompanyCountry).filter(
            and_(
                CompanyCountry.company_id == company_id,
                CompanyCountry.country_id == country_id,
                CompanyCountry.is_active == True
            )
        )
    )
    return result.scalar_one_or_none()


async def get_billing_prefix(
    db: AsyncSession, 
    company_id: int, 
    country_id: int
) -> Optional[str]:
    """Obtener prefijo de facturación para una compañía y país"""
    company_country = await get_company_country_by_combination(db, company_id, country_id)
    return company_country.billing_prefix if company_country else None
