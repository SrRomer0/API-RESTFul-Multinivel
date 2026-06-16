from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.user import User
from app.schemas.invoice import InvoiceResponse, InvoiceDetailResponse
from app.schemas.pagination import PaginationParams, PaginatedResponse, FilterParam
from app.crud import invoice as crud_invoice

router = APIRouter()

@router.post("/generate/{order_id}", response_model=InvoiceDetailResponse)
async def generate_invoice(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Generar una factura a partir de un pedido pagado.
    Los usuarios solo pueden generar facturas de sus propios pedidos, 
    o un admin puede generarlas. O bien, el sistema lo llama automáticamente.
    """
    try:
        # Nota: La seguridad sobre el dueño del pedido podría validarse dentro del CRUD
        # o aquí verificando el pedido primero. crud_order lo haría si inyectamos crud_order.
        invoice = await crud_invoice.generate_invoice_from_order(db=db, order_id=order_id)
        
        # Validación de permisos: un usuario no Admin no puede generar facturas de otros
        if current_user.role != "admin" and invoice.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="No tienes permisos para generar esta factura.")
            
        return invoice
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=PaginatedResponse[InvoiceResponse])
async def read_invoices(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None, description="Buscar número de factura"),
    invoice_number: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    order_by: Optional[str] = Query("issue_date"),
    order_dir: Optional[str] = Query("desc"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Obtener lista de facturas extrayendo datos relevantes.
    """
    filters = []
    if invoice_number:
        filters.append(FilterParam(field="invoice_number", value=invoice_number, operator="ilike"))
    if status:
        filters.append(FilterParam(field="status", value=status, operator="eq"))

    # Los usuarios normales solo ven sus facturas
    user_id_filter = current_user.id if current_user.role != "admin" else None

    pagination = PaginationParams(
        page=page,
        page_size=page_size,
        filters=filters,
        search=search,
        search_fields=["invoice_number"],
        order_by=order_by,
        order_dir=order_dir
    )
    
    items = await crud_invoice.get_invoices_paginated(db, pagination, user_id=user_id_filter)
    total = await crud_invoice.get_invoices_count_paginated(db, pagination, user_id=user_id_filter)
    
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

@router.get("/{invoice_id}", response_model=InvoiceDetailResponse)
async def read_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Ver el detalle completo de una factura.
    """
    invoice = await crud_invoice.get_invoice_by_id(db=db, invoice_id=invoice_id)

    if not invoice:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
        
    if invoice.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para ver esta factura")
        
    return invoice
