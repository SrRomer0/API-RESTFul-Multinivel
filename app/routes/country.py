from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from app import crud
from app.schemas.country import CountryOut, CountryCreate, CountryUpdate
from app.schemas.pagination import PaginationParams, PaginatedResponse, FilterParam
from app.core.database import get_db
from app.core.security import get_current_user, require_admin

router = APIRouter(
    tags=["locations"],
    responses={404: {"description": "Not found"}},
)

@router.get("/", response_model=PaginatedResponse[CountryOut], summary="List countries", description="Obtener todos los países paginados (público)")
async def read_countries(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=1000, description="Elementos por página"),
    size: Optional[int] = Query(None, ge=1, le=1000, description="Alias para page_size"),
    search: Optional[str] = Query(None, description="Búsqueda general"),
    name: Optional[str] = Query(None, description="Filtrar por nombre"),
    state: Optional[int] = Query(None, description="Filtrar por estado"),
    code: Optional[str] = Query(None, description="Filtrar por código"),
    order_by: Optional[str] = Query(None, description="Campo para ordenar (id, name, code, state, etc.)"),
    order_dir: Optional[str] = Query("asc", description="Dirección del ordenamiento (asc/desc)"),
    # Aliases para camelCase
    orderBy: Optional[str] = Query(None, description="Alias para order_by"),
    orderDir: Optional[str] = Query(None, description="Alias para order_dir"),
    db: AsyncSession = Depends(get_db)
):
    # Usar los aliases si están presentes
    final_order_by = orderBy if orderBy else order_by
    final_order_dir = orderDir if orderDir else order_dir
    
    # Construir filtros dinámicamente
    filters = []
    if name:
        filters.append(FilterParam(field="name", value=name, operator="ilike"))
    if state is not None:
        filters.append(FilterParam(field="state", value=state, operator="eq"))
    if code:
        filters.append(FilterParam(field="code", value=code, operator="ilike"))
    
    pagination = PaginationParams(
        page=page, 
        page_size=page_size,
        size=size,  # Se manejará en el constructor
        filters=filters,
        search=search,
        search_fields=["name", "code"],  # Campos donde buscar
        order_by=final_order_by,
        order_dir=final_order_dir
    )
    
    return await crud.country.get_countries(db, pagination)

@router.get("/{country_id}", response_model=CountryOut, summary="Get country by ID", description="Obtener un país por ID (público)")
async def read_country(country_id: int, db: AsyncSession = Depends(get_db)):
    db_country = await crud.country.get_country(db, country_id)
    if not db_country:
        raise HTTPException(status_code=404, detail="Country not found")
    return db_country

@router.post("/", response_model=CountryOut, status_code=status.HTTP_201_CREATED, summary="Create country", description="Crear país (solo admin)")
async def create_country(country: CountryCreate, db: AsyncSession = Depends(get_db), user=Depends(require_admin)):
    db_country = await crud.country.create_country(db, country)
    if not db_country:
        raise HTTPException(status_code=400, detail="Error creating country")
    return db_country

@router.put("/{country_id}", response_model=CountryOut, summary="Update country", description="Actualizar país (solo admin)")
async def update_country(country_id: int, country: CountryUpdate, db: AsyncSession = Depends(get_db), user=Depends(require_admin)):
    db_country = await crud.country.update_country(db, country_id, country)
    if not db_country:
        raise HTTPException(status_code=404, detail="Country not found")
    return db_country

@router.delete("/{country_id}", response_model=CountryOut, summary="Delete country", description="Eliminar país (solo admin)")
async def delete_country(country_id: int, db: AsyncSession = Depends(get_db), user=Depends(require_admin)):
    db_country = await crud.country.delete_country(db, country_id)
    if not db_country:
        raise HTTPException(status_code=404, detail="Country not found")
    return db_country
