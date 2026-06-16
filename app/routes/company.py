from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.company import Company, CompanyWithDetails, CompanyCreate, CompanyUpdate
from app.schemas.pagination import PaginatedResponse
from app.crud.company import (
    get_company, get_companies, get_companies_count, 
    create_company as crud_create_company, 
    update_company as crud_update_company,
    delete_company as crud_delete_company,
    get_company_by_tax_id, get_company_by_email
)

router = APIRouter()

@router.post("/", response_model=Company)
async def create_company(
    *,
    db: AsyncSession = Depends(get_db),
    company_in: CompanyCreate,
    current_user: User = Depends(get_current_active_user)
) -> Company:
    """
    Crear una nueva compañía.
    Solo admins pueden crear compañías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear compañías")
    
    # Verificar si ya existe una compañía con el mismo tax_id
    if company_in.tax_id:
        db_company = await get_company_by_tax_id(db, company_in.tax_id)
        if db_company:
            raise HTTPException(status_code=400, detail="Ya existe una compañía con este Tax ID")
    
    # Verificar si ya existe una compañía con el mismo email
    if company_in.email:
        db_company = await get_company_by_email(db, company_in.email)
        if db_company:
            raise HTTPException(status_code=400, detail="Ya existe una compañía con este email")
    
    return await crud_create_company(db=db, company=company_in)

@router.get("/", response_model=PaginatedResponse[Company])
async def read_companies(
    *,
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0, description="Número de registros a omitir"),
    limit: int = Query(50, ge=1, le=100, description="Límite de registros por página"),
    search: Optional[str] = Query(None, description="Búsqueda por nombre, nombre legal o email"),
    current_user: User = Depends(get_current_active_user)
) -> PaginatedResponse[Company]:
    """
    Obtener lista paginada de compañías.
    Solo admins pueden ver todas las compañías.
    Los customers solo pueden ver su propia compañía.
    """
    if current_user.role == "admin":
        companies = await get_companies(
            db=db, skip=skip, limit=limit, search=search
        )
        total = await get_companies_count(db=db, search=search)
    else:
        # Los customers solo pueden ver su propia compañía
        company = await get_company(db=db, company_id=current_user.company_id)
        if not company:
            raise HTTPException(status_code=404, detail="Compañía no encontrada")
        companies = [company]
        total = 1
        skip = 0
        limit = 1
    
    return PaginatedResponse.create(
        items=companies,
        total=total,
        page=skip // limit + 1,
        page_size=limit
    )

@router.get("/{company_id}", response_model=Company)
async def read_company(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: int,
    current_user: User = Depends(get_current_active_user)
) -> Company:
    """
    Obtener una compañía por ID.
    Los admins pueden ver cualquier compañía.
    Los customers solo pueden ver su propia compañía.
    """
    if current_user.role != "admin" and current_user.company_id != company_id:
        raise HTTPException(status_code=403, detail="No tienes permisos para ver esta compañía")
    
    company = await get_company(db=db, company_id=company_id)
    if not company:
        raise HTTPException(status_code=404, detail="Compañía no encontrada")
    
    return company

@router.put("/{company_id}", response_model=Company)
async def update_company(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: int,
    company_in: CompanyUpdate,
    current_user: User = Depends(get_current_active_user)
) -> Company:
    """
    Actualizar una compañía.
    Solo admins pueden actualizar compañías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar compañías")
    
    # Verificar si ya existe otra compañía con el mismo tax_id
    if company_in.tax_id:
        db_company = await get_company_by_tax_id(db, company_in.tax_id)
        if db_company and db_company.id != company_id:
            raise HTTPException(status_code=400, detail="Ya existe otra compañía con este Tax ID")
    
    # Verificar si ya existe otra compañía con el mismo email
    if company_in.email:
        db_company = await get_company_by_email(db, company_in.email)
        if db_company and db_company.id != company_id:
            raise HTTPException(status_code=400, detail="Ya existe otra compañía con este email")
    
    company = await crud_update_company(db=db, company_id=company_id, company=company_in)
    if not company:
        raise HTTPException(status_code=404, detail="Compañía no encontrada")
    
    return company

@router.delete("/{company_id}")
async def delete_company(
    *,
    db: AsyncSession = Depends(get_db),
    company_id: int,
    current_user: User = Depends(get_current_active_user)
):
    """
    Eliminar una compañía (soft delete).
    Solo admins pueden eliminar compañías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para eliminar compañías")
    
    success = await crud_delete_company(db=db, company_id=company_id)
    if not success:
        raise HTTPException(status_code=404, detail="Compañía no encontrada")
    
    return {"message": "Compañía eliminada correctamente"}
