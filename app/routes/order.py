from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.order import (
    OrderCreate,
    OrderUpdate,
    OrderInDBBase,
    OrderResponse,
    OrderItemCreate,
    OrderItemInDB,
)
from app.schemas.pagination import PaginationParams, PaginatedResponse, FilterParam
from app.crud import order as crud_order

router = APIRouter()

@router.post("/", response_model=OrderResponse)
async def create_order(
    order: OrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Crear un nuevo pedido
    """
    # SEGURIDAD: Forzamos que el pedido se asigne al usuario logueado
    # a menos que sea un administrador creando un pedido para otro.
    if current_user.role != "admin":
        order.customer_id = current_user.id
        
    try:
        return await crud_order.create_order(db=db, order_in=order)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=PaginatedResponse[OrderResponse])
async def read_orders(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=100, description="Elementos por página"),
    size: Optional[int] = Query(None, ge=1, le=100, description="Alias para page_size"),
    search: Optional[str] = Query(None, description="Buscar en número de orden, dirección, etc."),
    order_number: Optional[str] = Query(None, description="Filtrar por número de orden"),
    status: Optional[str] = Query(None, description="Filtrar por estado"),
    payment_status: Optional[str] = Query(None, description="Filtrar por estado de pago"),
    customer_id: Optional[int] = Query(None, description="Filtrar por ID de cliente"),
    order_by: Optional[str] = Query(None, description="Campo para ordenar (id, order_number, total_amount, created_at, etc.)"),
    order_dir: Optional[str] = Query("desc", description="Dirección del ordenamiento (asc/desc)"),
    orderBy: Optional[str] = Query(None, description="Alias para order_by"),
    orderDir: Optional[str] = Query(None, description="Alias para order_dir"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Obtener lista paginada de pedidos.
    Los usuarios solo ven sus propios pedidos, los admins ven todos.
    """
    final_order_by = orderBy if orderBy else order_by
    final_order_dir = orderDir if orderDir else order_dir

    filters = []
    if order_number:
        filters.append(FilterParam(field="order_number", value=order_number, operator="ilike"))
    if status:
        filters.append(FilterParam(field="status", value=status, operator="eq"))
    if payment_status:
        filters.append(FilterParam(field="payment_status", value=payment_status, operator="eq"))
    if customer_id is not None:
        filters.append(FilterParam(field="customer_id", value=customer_id, operator="eq"))
    
    # Los usuarios solo ven sus propios pedidos, los admins ven todos
    if current_user.role != "admin":
        filters.append(FilterParam(field="customer_id", value=current_user.id, operator="eq"))

    pagination = PaginationParams(
        page=page,
        page_size=page_size,
        size=size,
        filters=filters,
        search=search,
        search_fields=["order_number", "shipping_address", "billing_address", "notes"],
        order_by=final_order_by,
        order_dir=final_order_dir
    )
    items = await crud_order.get_orders_paginated(db, pagination)
    # Obtener el total de elementos para la paginación
    total = await crud_order.get_orders_count_paginated(db, pagination)
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

@router.get("/{order_id}", response_model=OrderResponse)
async def read_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Obtener un pedido por ID,
    Solo se puede ver si es el dueño del pedido o si es admin
    """
    order = await crud_order.get_order_by_id(db=db, order_id=order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if order.customer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para ver este pedido")
    return order

@router.get("/customer/{customer_id}", response_model=List[OrderResponse])
async def read_orders_by_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Obtener lista de pedidos de un cliente específico.
    Solo se puede ver si es el dueño del pedido o si es admin
    """
    if customer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para ver los pedidos de este cliente")

    return await crud_order.get_orders_by_customer(db=db, customer_id=customer_id)

@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order(
    order_id: int,
    order_update: OrderUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Actualizar un pedido,
    Solo admins pueden actualizar un pedido
    """
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar este pedido")

    try:
        updated_order = await crud_order.update_order(db=db, order_id=order_id, order_update=order_update)
        if not updated_order:
            raise HTTPException(status_code=404, detail="Pedido no encontrado")
        return updated_order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{order_id}")
async def delete_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Cancelar un pedido,
    Solo si eres dueño del pedido o admin puedes cancelar el pedido
    """
    order = await crud_order.get_order_by_id(db=db, order_id=order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
        
    if order.customer_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para cancelar este pedido")

    try:
        success = await crud_order.delete_order(db=db, order_id=order_id)
        if not success:
            raise HTTPException(status_code=400, detail="No se pudo cancelar el pedido")
        return {"message": "Pedido cancelado correctamente"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
