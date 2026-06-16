from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import and_, desc, func, select
from app.models.company import Company
from app.schemas.company import CompanyCreate, CompanyUpdate


async def get_company(db: AsyncSession, company_id: int) -> Optional[Company]:
    """Obtener una compañía por ID"""
    result = await db.execute(
        select(Company).filter(
            and_(Company.id == company_id, Company.is_active == True)
        )
    )
    return result.scalar_one_or_none()


async def get_companies(
    db: AsyncSession, 
    skip: int = 0, 
    limit: int = 100,
    search: Optional[str] = None
) -> List[Company]:
    """Obtener lista de compañías con paginación y búsqueda"""
    query = select(Company).filter(Company.is_active == True)
    
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            Company.name.ilike(search_filter)
            | Company.legal_name.ilike(search_filter)
            | Company.email.ilike(search_filter)
        )
    
    query = query.order_by(desc(Company.created_at)).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def get_companies_count(db: AsyncSession, search: Optional[str] = None) -> int:
    """Obtener conteo total de compañías"""
    query = select(func.count(Company.id)).filter(Company.is_active == True)
    
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            Company.name.ilike(search_filter)
            | Company.legal_name.ilike(search_filter)
            | Company.email.ilike(search_filter)
        )
    
    result = await db.execute(query)
    return result.scalar()


async def create_company(db: AsyncSession, company: CompanyCreate) -> Company:
    """Crear una nueva compañía"""
    db_company = Company(**company.dict())
    db.add(db_company)
    try:
        await db.commit()
        await db.refresh(db_company)
        return db_company
    except Exception as e:
        await db.rollback()
        raise e


async def update_company(
    db: AsyncSession, 
    company_id: int, 
    company: CompanyUpdate
) -> Optional[Company]:
    """Actualizar una compañía existente"""
    db_company = await get_company(db, company_id)
    if not db_company:
        return None
    
    update_data = company.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_company, field, value)
    
    await db.commit()
    await db.refresh(db_company)
    return db_company


async def delete_company(db: AsyncSession, company_id: int) -> bool:
    """Eliminar una compañía (soft delete)"""
    db_company = await get_company(db, company_id)
    if not db_company:
        return False
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_company)
    await db.commit()
    return True


async def get_company_by_tax_id(db: AsyncSession, tax_id: str) -> Optional[Company]:
    """Obtener compañía por Tax ID"""
    result = await db.execute(
        select(Company).filter(
            and_(Company.tax_id == tax_id, Company.is_active == True)
        )
    )
    return result.scalar_one_or_none()


async def get_company_by_email(db: AsyncSession, email: str) -> Optional[Company]:
    """Obtener compañía por email"""
    result = await db.execute(
        select(Company).filter(
            and_(Company.email == email, Company.is_active == True)
        )
    )
    return result.scalar_one_or_none()
