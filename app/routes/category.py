from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.category import (
    Category,
    CategoryWithChildren,
    CategoryWithParent,
    CategoryTree,
    CategoryCreate,
    CategoryUpdate
)
from app.schemas.pagination import PaginationParams, PaginatedResponse, FilterParam
from app.crud import category as crud_category

router = APIRouter()

@router.post("/", response_model=CategoryWithParent, status_code=201)
async def create_category(
    *,
    db: AsyncSession = Depends(get_db),
    category_in: CategoryCreate,
    current_user: User = Depends(get_current_active_user)
) -> CategoryWithParent:
    """
    Crear una nueva categoría.
    Solo admins pueden crear categorías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear categorías")
    
    try:
        return await crud_category.create_category(db=db, category=category_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/bulk", response_model=List[CategoryWithParent], status_code=201)
async def create_categories_bulk(
    *,
    db: AsyncSession = Depends(get_db),
    categories_in: List[CategoryCreate],
    current_user: User = Depends(get_current_active_user)
) -> List[CategoryWithParent]:
    """
    Crear múltiples categorías a la vez.
    Solo admins pueden crear categorías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear categorías")
    
    results = []
    for category_in in categories_in:
        try:
            res = await crud_category.create_category(db=db, category=category_in)
            results.append(res)
        except ValueError as e:
            # En un bulk, podríamos decidir si fallar todo o continuar. 
            # Aquí lanzamos error para mantener atomicidad simple.
            raise HTTPException(status_code=400, detail=f"Error en categoría '{category_in.name}': {str(e)}")
    
    return results

@router.get("/", response_model=PaginatedResponse[CategoryWithParent])
async def read_categories(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=100, description="Elementos por página"),
    size: Optional[int] = Query(None, ge=1, le=100, description="Alias para page_size"),
    search: Optional[str] = Query(None, description="Buscar en nombre, descripción o slug"),
    name: Optional[str] = Query(None, description="Filtrar por nombre"),
    slug: Optional[str] = Query(None, description="Filtrar por slug"),
    parent_category_id: Optional[int] = Query(None, description="Filtrar por ID de categoría padre"),
    tax_category: Optional[str] = Query(None, description="Filtrar por categoría fiscal"),
    order_by: Optional[str] = Query(None, description="Campo para ordenar (id, name, slug, sort_order, created_at, etc.)"),
    order_dir: Optional[str] = Query("asc", description="Dirección del ordenamiento (asc/desc)"),
    orderBy: Optional[str] = Query(None, description="Alias para order_by"),
    orderDir: Optional[str] = Query(None, description="Alias para order_dir"),
    db: AsyncSession = Depends(get_db)
):
    """
    Obtener lista paginada de categorías.
    Endpoint público - solo muestra categorías activas y visibles.
    """
    final_order_by = orderBy if orderBy else order_by
    final_order_dir = orderDir if orderDir else order_dir

    filters = []
    if name:
        filters.append(FilterParam(field="name", value=name, operator="ilike"))
    if slug:
        filters.append(FilterParam(field="slug", value=slug, operator="ilike"))
    if parent_category_id is not None:
        filters.append(FilterParam(field="parent_category_id", value=parent_category_id, operator="eq"))
    if tax_category:
        filters.append(FilterParam(field="tax_category", value=tax_category, operator="eq"))
    filters.append(FilterParam(field="is_active", value=1, operator="eq"))
    filters.append(FilterParam(field="is_visible", value=True, operator="eq"))

    pagination = PaginationParams(
        page=page,
        page_size=page_size,
        size=size,
        filters=filters,
        search=search,
        search_fields=["name", "description", "slug"],
        order_by=final_order_by,
        order_dir=final_order_dir
    )
    items = await crud_category.get_categories_paginated(db, pagination)
    # Obtener el total de elementos para la paginación
    total = await crud_category.get_categories_count_paginated(db, pagination)
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

@router.get("/tree", response_model=List[CategoryTree])
async def read_category_tree(
    *,
    db: AsyncSession = Depends(get_db),
    is_active: Optional[bool] = Query(True, description="Filtrar por estado activo")
) -> List[CategoryTree]:
    """
    Obtener el árbol completo de categorías.
    Endpoint público - solo muestra categorías activas.
    """
    # Para endpoint público, forzar solo categorías activas
    is_active = True
    
    return await crud_category.get_category_tree(db=db, is_active=is_active)

@router.get("/roots", response_model=List[CategoryWithChildren])
async def read_root_categories(
    *,
    db: AsyncSession = Depends(get_db),
    is_active: Optional[bool] = Query(True, description="Filtrar por estado activo"),
    is_visible: Optional[bool] = Query(True, description="Filtrar por visibilidad"),
    order_by: str = Query("sort_order", description="Campo por el cual ordenar", regex="^(id|name|slug|sort_order|created_at|updated_at|commission_rate|return_policy_days)$"),
    sort_direction: str = Query("asc", description="Dirección del ordenamiento", regex="^(asc|desc)$")
) -> List[CategoryWithChildren]:
    """
    Obtener solo las categorías raíz (sin padre).
    Endpoint público - solo muestra categorías activas y visibles.
    """
    # Para endpoint público, forzar solo categorías activas y visibles
    is_active = True
    is_visible = True
    
    return await crud_category.get_root_categories(
        db=db,
        is_active=is_active,
        is_visible=is_visible,
        order_by=order_by,
        sort_direction=sort_direction
    )

@router.get("/{category_id}", response_model=CategoryWithParent)
async def read_category(
    *,
    db: AsyncSession = Depends(get_db),
    category_id: int
) -> CategoryWithParent:
    """
    Obtener una categoría por ID.
    Endpoint público - solo muestra categorías activas y visibles.
    """
    category = await crud_category.get_category(db=db, category_id=category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    
    # Para endpoint público, solo mostrar categorías activas y visibles
    if not (category.is_active == True) or not category.is_visible:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    
    return category

@router.get("/slug/{slug}", response_model=CategoryWithParent)
async def read_category_by_slug(
    *,
    db: AsyncSession = Depends(get_db),
    slug: str
) -> CategoryWithParent:
    """
    Obtener una categoría por slug.
    Endpoint público - solo muestra categorías activas y visibles.
    """
    category = await crud_category.get_category_by_slug(db=db, slug=slug)
    if not category:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    
    # Para endpoint público, solo mostrar categorías activas y visibles
    if not (category.is_active == True) or not category.is_visible:
        raise HTTPException(status_code=404, detail="Categoría no encontrada")
    
    return category

@router.patch("/{category_id}", response_model=CategoryWithParent)
async def update_category(
    *,
    db: AsyncSession = Depends(get_db),
    category_id: int,
    category_in: CategoryUpdate,
    current_user: User = Depends(get_current_active_user)
) -> CategoryWithParent:
    """
    Actualizar una categoría.
    Solo admins pueden actualizar categorías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar categorías")
    
    try:
        category = await crud_category.update_category(
            db=db, category_id=category_id, category=category_in
        )
        if not category:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        return category
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{category_id}")
async def delete_category(
    *,
    db: AsyncSession = Depends(get_db),
    category_id: int,
    current_user: User = Depends(get_current_active_user)
):
    """
    Eliminar una categoría (soft delete).
    Solo admins pueden eliminar categorías.
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para eliminar categorías")
    
    try:
        success = await crud_category.delete_category(db=db, category_id=category_id)
        if not success:
            raise HTTPException(status_code=404, detail="Categoría no encontrada")
        return {"message": "Categoría eliminada correctamente"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{parent_id}/children", response_model=List[CategoryWithChildren])
async def read_category_children(
    *,
    db: AsyncSession = Depends(get_db),
    parent_id: int,
    is_active: bool = Query(True, description="Filtrar por estado activo")
) -> List[CategoryWithChildren]:
    """
    Obtener todas las categorías hijas de una categoría padre.
    Endpoint público - solo muestra categorías activas.
    """
    # Verificar que la categoría padre existe y es visible
    parent_category = await crud_category.get_category(db=db, category_id=parent_id)
    if not parent_category:
        raise HTTPException(status_code=404, detail="Categoría padre no encontrada")
    
    # Para endpoint público, verificar que la categoría padre sea activa y visible
    if not (parent_category.is_active == True) or not parent_category.is_visible:
        raise HTTPException(status_code=404, detail="Categoría padre no encontrada")
    
    # Para endpoint público, forzar solo categorías activas
    is_active = True
    
    return await crud_category.get_categories_by_parent(
        db=db,
        parent_id=parent_id,
        is_active=is_active
    )

# ============================================================================
# ENDPOINTS ADMINISTRATIVOS (REQUIEREN AUTENTICACIÓN)
# ============================================================================

@router.get("/admin/all", response_model=PaginatedResponse[CategoryWithParent])
async def read_all_categories_admin(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=100, description="Elementos por página"),
    size: Optional[int] = Query(None, ge=1, le=100, description="Alias para page_size"),
    search: Optional[str] = Query(None, description="Buscar en nombre, descripción o slug"),
    name: Optional[str] = Query(None, description="Filtrar por nombre"),
    slug: Optional[str] = Query(None, description="Filtrar por slug"),
    parent_category_id: Optional[int] = Query(None, description="Filtrar por ID de categoría padre"),
    is_active: Optional[bool] = Query(None, description="Filtrar por estado activo (true o false)"),
    is_visible: Optional[bool] = Query(None, description="Filtrar por visibilidad (true o false)"),
    order_by: Optional[str] = Query("id", description="Campo para ordenar"),
    order_dir: Optional[str] = Query("asc", description="Dirección del ordenamiento (asc/desc)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
) -> PaginatedResponse[CategoryWithParent]:
    """
    Obtener lista paginada de categorías para administradores.
    Solo admins pueden ver todas las categorías (incluidas inactivas/ocultas).
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para acceder a este endpoint")

    filters = []
    if name:
        filters.append(FilterParam(field="name", value=name, operator="ilike"))
    if slug:
        filters.append(FilterParam(field="slug", value=slug, operator="ilike"))
    if parent_category_id is not None:
        filters.append(FilterParam(field="parent_category_id", value=parent_category_id, operator="eq"))
    if is_active is not None:
        filters.append(FilterParam(field="is_active", value=1 if is_active else 0, operator="eq"))
    if is_visible is not None:
        filters.append(FilterParam(field="is_visible", value=is_visible, operator="eq"))

    pagination = PaginationParams(
        page=page,
        page_size=page_size,
        size=size,
        filters=filters,
        search=search,
        search_fields=["name", "description", "slug"],
        order_by=order_by,
        order_dir=order_dir
    )
    items = await crud_category.get_categories_paginated(db, pagination)
    total = await crud_category.get_categories_count_paginated(db, pagination)
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )
