from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.company_country import CompanyCountry, CompanyCountryWithDetails, CompanyCountryCreate, CompanyCountryUpdate
from app.schemas.pagination import PaginatedResponse
from app.crud import company_country as crud_company_country
from app.crud import company as crud_company
from app.crud import country as crud_country

router = APIRouter()

@router.post("/", response_model=CompanyCountryWithDetails)
async def create_company_country(
    *,
    db: AsyncSession = Depends(get_db),
    company_country_in: CompanyCountryCreate,
    current_user: User = Depends(get_current_active_user)
) -> CompanyCountryWithDetails:
    """
    Crear una nueva configuración de país para una compañía.
    Solo admins pueden crear configuraciones.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear configuraciones")
    
    # Verificar que la compañía existe
    company = await crud_company.get_company(db, company_country_in.company_id)
    if not company:
        raise HTTPException(status_code=400, detail="La compañía especificada no existe")
    
    # Verificar que el país existe
    country = await crud_country.get_country(db, company_country_in.country_id)
    if not country:
        raise HTTPException(status_code=400, detail="El país especificado no existe")
    
    # Verificar que no existe ya una configuración para esta combinación
    existing = await crud_company_country.get_company_country_by_combination(
        db, company_country_in.company_id, company_country_in.country_id
    )
    if existing:
        raise HTTPException(
            status_code=400, 
            detail="Ya existe una configuración para esta compañía y país"
        )
    
    return await crud_company_country.create_company_country(db=db, company_country=company_country_in)

@router.get("/", response_model=PaginatedResponse[CompanyCountryWithDetails])
async def read_company_countries(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: Optional[int] = Query(None, description="Filtrar por ID de compañía"),
    country_id: Optional[int] = Query(None, description="Filtrar por ID de país"),
    skip: int = Query(0, ge=0, description="Número de registros a omitir"),
    limit: int = Query(50, ge=1, le=100, description="Límite de registros por página"),
    current_user: User = Depends(get_current_active_user)
) -> PaginatedResponse[CompanyCountryWithDetails]:
    """
    Obtener lista paginada de configuraciones de países.
    Los admins pueden ver todas las configuraciones.
    Los customers solo pueden ver configuraciones de su compañía.
    """
    # Si no es admin, solo puede ver su propia compañía
    if current_user.role != "admin":
        company_id = current_user.company_id
    
    company_countries = await crud_company_country.get_company_countries(
        db=db, company_id=company_id, country_id=country_id, skip=skip, limit=limit
    )
    total = await crud_company_country.get_company_countries_count(
        db=db, company_id=company_id, country_id=country_id
    )
    
    return PaginatedResponse.create(
        items=company_countries,
        total=total,
        page=skip // limit + 1,
        page_size=limit
    )

@router.get("/{company-country-id}", response_model=CompanyCountryWithDetails)
async def read_company_country(
    *,
    db: AsyncSession = Depends(get_db),
    company_country_id: int,
    current_user: User = Depends(get_current_active_user)
) -> CompanyCountryWithDetails:
    """
    Obtener una configuración de país por ID.
    Los admins pueden ver cualquier configuración.
    Los customers solo pueden ver configuraciones de su compañía.
    """
    company_country = await crud_company_country.get_company_country(db=db, company_country_id=company_country_id)
    if not company_country:
        raise HTTPException(status_code=404, detail="Configuración no encontrada")
    
    # Verificar permisos
    if current_user.role != "admin" and current_user.company_id != company_country.company_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para ver esta configuración")
    
    return company_country

@router.put("/{company-country-id}", response_model=CompanyCountryWithDetails)
async def update_company_country(
    *,
    db: AsyncSession = Depends(get_db),
    company_country_id: int,
    company_country_in: CompanyCountryUpdate,
    current_user: User = Depends(get_current_active_user)
) -> CompanyCountryWithDetails:
    """
    Actualizar una configuración de país.
    Solo admins pueden actualizar configuraciones.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar configuraciones")
    
    company_country = await crud_company_country.update_company_country(
        db=db, company_country_id=company_country_id, company_country=company_country_in
    )
    if not company_country:
        raise HTTPException(status_code=404, detail="Configuración no encontrada")
    
    return company_country

@router.delete("/{company-country-id}")
async def delete_company_country(
    *,
    db: AsyncSession = Depends(get_db),
    company_country_id: int,
    current_user: User = Depends(get_current_active_user)
):
    """
    Eliminar una configuración de país.
    Solo admins pueden eliminar configuraciones.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para eliminar configuraciones")
    
    success = await crud_company_country.delete_company_country(db=db, company_country_id=company_country_id)
    if not success:
        raise HTTPException(status_code=404, detail="Configuración no encontrada")
    
    return {"message": "Configuración eliminada correctamente"}

@router.get("/billing-prefix/{company-id}/{country-id}")
async def get_billing_prefix(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: int,
    country_id: int,
    current_user: User = Depends(get_current_active_user)
):
    """
    Obtener el prefijo de facturación para una compañía y país.
    Los admins pueden consultar cualquier combinación.
    Los customers solo pueden consultar su propia compañía.
    """
    if current_user.role != "admin" and current_user.company_id != company_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para consultar esta información")
    
    billing_prefix = await crud_company_country.get_billing_prefix(db, company_id, country_id)
    if not billing_prefix:
        raise HTTPException(
            status_code=404, 
            detail="No se encontró configuración de país para esta compañía"
        )
    
    return {"billing_prefix": billing_prefix}
