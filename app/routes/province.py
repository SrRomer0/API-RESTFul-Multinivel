from fastapi import APIRouter, Depends, HTTPException, status, Query, Body
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from app.crud.province import update_province, delete_province, get_provinces, get_province, create_province
from app.schemas.province import ProvinceOut, ProvinceCreate, ProvinceUpdate
from app.schemas.pagination import PaginationParams, PaginatedResponse, FilterParam
from app.core.database import get_db
from app.core.security import get_current_user, require_admin

router = APIRouter(
    tags=["locations"],
    responses={404: {"description": "Not found"}},
)

@router.get("/", response_model=PaginatedResponse[ProvinceOut], summary="List provinces", description="Obtener todas las provincias paginadas con filtros (público)")
async def read_provinces(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=1000, description="Elementos por página"),
    size: Optional[int] = Query(None, ge=1, le=1000, description="Alias para page_size"),
    search: Optional[str] = Query(None, description="Búsqueda general"),
    name: Optional[str] = Query(None, description="Filtrar por nombre"),
    state: Optional[int] = Query(None, description="Filtrar por estado"),
    country_id: Optional[int] = Query(None, description="Filtrar por ID de país"),
    country_name: Optional[str] = Query(None, description="Filtrar por nombre de país"),
    abbreviation_iva: Optional[str] = Query(None, description="Filtrar por abreviación IVA"),
    order_by: Optional[str] = Query(None, description="Campo para ordenar (id, name, state, country_name, etc.)"),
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
    if country_id:
        filters.append(FilterParam(field="country_id", value=country_id, operator="eq"))
    if country_name:
        filters.append(FilterParam(field="country_name", value=country_name, operator="ilike"))
    if abbreviation_iva:
        filters.append(FilterParam(field="abbreviation_iva", value=abbreviation_iva, operator="ilike"))
    
    pagination = PaginationParams(
        page=page, 
        page_size=page_size,
        size=size,  # Se manejará en el constructor
        filters=filters,
        search=search,
        search_fields=["name", "abbreviation_iva", "country_name"],  # Incluir country_name en búsqueda
        order_by=final_order_by,
        order_dir=final_order_dir
    )
    
    return await get_provinces(db, pagination , True)

@router.post("/search", response_model=PaginatedResponse[ProvinceOut], summary="Search provinces with complex filters", description="Búsqueda avanzada de provincias con filtros complejos")
async def search_provinces(
    pagination: PaginationParams = Body(...),
    db: AsyncSession = Depends(get_db)
):
    return await get_provinces(db, pagination)

@router.get("/{province_id}", response_model=ProvinceOut, summary="Get province by ID", description="Obtener una provincia por ID (público)")
async def read_province(province_id: int, db: AsyncSession = Depends(get_db)):
    db_province = await get_province(db, province_id=province_id)
    if not db_province:
        raise HTTPException(status_code=404, detail="Province not found")
    return db_province

@router.post("/", response_model=ProvinceOut, status_code=status.HTTP_201_CREATED, summary="Create province", description="Crear provincia (solo admin)")
async def create_province(province: ProvinceCreate, db: AsyncSession = Depends(get_db), user=Depends(require_admin)):
    from app.crud import province as province_crud
    
    print(f"[DEBUG] Intentando crear provincia: {province.dict()}")
    
    try:
        db_province = await province_crud.create_province(db, province)
        if not db_province:
            print("[ERROR] La función create_province devolvió None")
            raise HTTPException(
                status_code=400, 
                detail=f"No se pudo crear la provincia. Verifica que el país con ID {province.country_id} exista y que no exista ya una provincia con el mismo nombre en ese país."
            )
        return db_province
    except Exception as e:
        print(f"[EXCEPTION] Error al crear provincia: {str(e)}")
        raise HTTPException(
            status_code=400,
            detail=f"Error al crear la provincia: {str(e)}"
        )

@router.put("/{province_id}", response_model=ProvinceOut, summary="Update province", description="Actualizar provincia (solo admin)")
async def update_province_route(province_id: int, province: ProvinceUpdate, db: AsyncSession = Depends(get_db), user=Depends(require_admin)):
    db_province = await update_province(db, province_id, province)
    if not db_province:
        raise HTTPException(status_code=404, detail="Province not found")
    return db_province

@router.delete("/{province_id}", response_model=ProvinceOut, summary="Delete province", description="Eliminar provincia lógicamente (solo admin)")
async def delete_province(province_id: int, db: AsyncSession = Depends(get_db), user=Depends(require_admin)):
    db_province = await delete_province(db, province_id, user_id=user.id)
    if not db_province:
        raise HTTPException(status_code=404, detail="Province not found")
    return db_province
