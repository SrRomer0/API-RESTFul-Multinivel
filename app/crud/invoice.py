from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func, or_
from datetime import datetime

from app.models.invoice import Invoice, InvoiceAddress, InvoiceItem, InvoiceType
from app.models.order import Order, OrderItem, OrderReturn
from app.models.user_address import UserAddress
from app.schemas.pagination import PaginationParams

async def get_invoice_by_id(db: AsyncSession, invoice_id: int) -> Optional[Invoice]:
    """Obtener una factura por ID con sus items y dirección cargados"""
    result = await db.execute(
        select(Invoice)
        .options(
            selectinload(Invoice.items),
            selectinload(Invoice.address)
        )
        .filter(Invoice.id == invoice_id)
    )
    return result.scalar_one_or_none()

async def get_invoices_paginated(db: AsyncSession, pagination: PaginationParams, user_id: Optional[int] = None) -> List[Invoice]:
    """Obtener lista de facturas con filtros y paginación"""
    query = select(Invoice)

    if user_id is not None:
        query = query.filter(Invoice.user_id == user_id)

    # Filtros dinámicos
    if pagination.filters:
        for f in pagination.filters:
            field = getattr(Invoice, f.field, None)
            if field is not None:
                if f.operator == "ilike" and isinstance(f.value, str):
                    query = query.filter(field.ilike(f"%{f.value}%"))
                elif f.operator == "eq":
                    query = query.filter(field == f.value)
                elif f.operator == "gt":
                    query = query.filter(field > f.value)
                elif f.operator == "lt":
                    query = query.filter(field < f.value)
                elif f.operator == "gte":
                    query = query.filter(field >= f.value)
                elif f.operator == "lte":
                    query = query.filter(field <= f.value)

    # Búsqueda general
    if pagination.search and pagination.search_fields:
        search_term = f"%{pagination.search}%"
        search_filters = [getattr(Invoice, field).ilike(search_term) 
                          for field in pagination.search_fields if hasattr(Invoice, field)]
        if search_filters:
            query = query.filter(or_(*search_filters))

    # Ordenamiento
    valid_order_fields = {
        "id": Invoice.id,
        "invoice_number": Invoice.invoice_number,
        "issue_date": Invoice.issue_date,
        "total_amount": Invoice.total_amount,
        "status": Invoice.status
    }
    order_field = valid_order_fields.get(pagination.order_by, Invoice.issue_date)
    if pagination.order_dir and pagination.order_dir.lower() == "desc":
        query = query.order_by(order_field.desc())
    else:
        query = query.order_by(order_field.asc())

    # Paginación
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())

    result = await db.execute(query)
    return result.scalars().unique().all()

async def get_invoices_count_paginated(db: AsyncSession, pagination: PaginationParams, user_id: Optional[int] = None) -> int:
    query = select(func.count(Invoice.id))
    
    if user_id is not None:
        query = query.filter(Invoice.user_id == user_id)

    # Filtros dinámicos
    if pagination.filters:
        for f in pagination.filters:
            field = getattr(Invoice, f.field, None)
            if field is not None:
                if f.operator == "ilike" and isinstance(f.value, str):
                    query = query.filter(field.ilike(f"%{f.value}%"))
                elif f.operator == "eq":
                    query = query.filter(field == f.value)
                elif f.operator == "gt":
                    query = query.filter(field > f.value)
                elif f.operator == "lt":
                    query = query.filter(field < f.value)
                elif f.operator == "gte":
                    query = query.filter(field >= f.value)
                elif f.operator == "lte":
                    query = query.filter(field <= f.value)

    # Búsqueda general
    if pagination.search and pagination.search_fields:
        search_term = f"%{pagination.search}%"
        search_filters = [getattr(Invoice, field).ilike(search_term) 
                          for field in pagination.search_fields if hasattr(Invoice, field)]
        if search_filters:
            query = query.filter(or_(*search_filters))
            
    result = await db.execute(query)
    return result.scalar_one()

async def generate_invoice_from_order(db: AsyncSession, order_id: int) -> Invoice:
    """
    Genera una factura inmutable sacando una 'foto' del pedido pagado,
    sus items y la dirección de facturación del cliente.
    """
    # 1. Obtener pedido con items
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items).selectinload(OrderItem.product))
        .filter(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise ValueError("Pedido no encontrado")
        
    if order.payment_status != "paid":
        raise ValueError("El pedido debe tener el estado de pago 'paid' para generar una factura")

    # 2. Comprobar si ya existe una factura
    existing = await db.execute(select(Invoice).filter(Invoice.order_id == order_id))
    if existing.scalar_one_or_none():
        raise ValueError("Este pedido ya tiene una factura generada")

    # 3. Generar número de factura (consecutivo)
    # Forma sencilla: contar facturas del año y sumar 1
    current_year = datetime.utcnow().year
    count_res = await db.execute(
        select(func.count(Invoice.id))
        .filter(func.extract('year', Invoice.issue_date) == current_year)
    )
    count = count_res.scalar_one()
    invoice_number = f"FAC-{current_year}-{count + 1:05d}"
    
    # 4. Crear factura principal
    invoice = Invoice(
        invoice_number=invoice_number,
        user_id=order.customer_id,
        order_id=order.id,
        total_amount=order.total_amount,
        tax_amount=order.tax_amount,
        status="paid"
    )
    db.add(invoice)
    await db.flush() # Para obtener el ID de la factura
    
    # 5. y 6. Crear snapshot de la dirección de facturación usando exactamente lo que se congeló en el pedido
    if not order.billing_address:
         raise ValueError("El pedido no dispone de una dirección de facturación válida para generar la factura.")
         
    city = None
    province_id = None
    country_id = None
    postal_code = None
    
    if order.billing_address_id:
        user_addr = await db.get(UserAddress, order.billing_address_id)
        if user_addr:
            city = user_addr.city
            province_id = user_addr.province_id
            country_id = user_addr.country_id
            postal_code = user_addr.postal_code

    invoice_address = InvoiceAddress(
        invoice_id=invoice.id,
        address=order.billing_address,
        city=city,
        province_id=province_id,
        country_id=country_id,
        postal_code=postal_code
    )
    db.add(invoice_address)
    
    # 7. Crear items de la factura copiando order_items
    for item in order.items:
        # Resolver el nombre del producto para dejarlo estático
        product_name = "Producto Desconocido"
        if item.product:
            product_name = item.product.name
            
        invoice_item = InvoiceItem(
            invoice_id=invoice.id,
            product_id=item.product_id,
            variant_id=item.variant_id,
            product_name=product_name,
            quantity=item.quantity,
            unit_price=item.price, # precio congelado en el pedido
            tax_rate=item.tax_rate,
            tax_amount=item.tax_amount,
            total=item.total
        )
        db.add(invoice_item)
        
    await db.commit()
    await db.refresh(invoice)
    
    # Retornar con las relaciones cargadas
    return await get_invoice_by_id(db, invoice.id)

async def generate_rectifying_invoice(db: AsyncSession, order_return_id: int) -> Invoice:
    """
    Genera un abono o factura rectificativa a partir de una orden de devolución.
    Los valores monetarios serán en negativo y se vinculará a la factura original.
    """
    # 1. Obtener la devolución y su orden
    result = await db.execute(
        select(OrderReturn)
        .options(selectinload(OrderReturn.order))
        .filter(OrderReturn.id == order_return_id)
    )
    order_return = result.scalar_one_or_none()
    
    if not order_return:
        raise ValueError("Devolución no encontrada")
        
    if order_return.status != "approved":
        raise ValueError("La devolución debe estar 'approved' para generar un abono")
        
    # 2. Obtener factura original de la cual colgar el abono
    orig_inv_res = await db.execute(
        select(Invoice)
        .options(selectinload(Invoice.items), selectinload(Invoice.address))
        .filter(Invoice.order_id == order_return.order_id)
        .filter(Invoice.invoice_type == InvoiceType.STANDARD.value)
    )
    original_invoice = orig_inv_res.scalar_one_or_none()
    
    if not original_invoice:
        raise ValueError("El pedido no tiene una factura pagada de la que generar abono.")
        
    # 3. Comprobar si ya existe un abono para esta devolución
    existing = await db.execute(select(Invoice).filter(Invoice.order_return_id == order_return_id))
    if existing.scalar_one_or_none():
        raise ValueError("Esta devolución ya cuenta con una factura rectificativa (Abono) generada.")

    # 4. Generar número de factura rectificativa: Ej: ABONO-2023-00001
    current_year = datetime.utcnow().year
    count_res = await db.execute(
        select(func.count(Invoice.id))
        .filter(func.extract('year', Invoice.issue_date) == current_year)
        .filter(Invoice.invoice_type == InvoiceType.RECTIFYING.value)
    )
    count = count_res.scalar_one()
    invoice_number = f"ABONO-{current_year}-{count + 1:05d}"
    
    # 5. Crear la factura rectificativa (Valores en formato absoluto invertido)
    # Si la devolucion es parcial (ej. refund_amount = 50), se usaría ese valor. 
    # Por ahora asumimos la devolucion total de la factura original para simplificar.
    refund_total = -abs(order_return.refund_amount if order_return.refund_amount else original_invoice.total_amount)
    # Porcentaje aproximado de impuestos para ajustarlo (en el futuro se puede sacar item por item devuelto)
    tax_percent = original_invoice.tax_amount / original_invoice.total_amount if original_invoice.total_amount > 0 else 0
    refund_tax = round(refund_total * tax_percent, 2)
    
    rectifying_invoice = Invoice(
        invoice_number=invoice_number,
        invoice_type=InvoiceType.RECTIFYING.value,
        user_id=original_invoice.user_id,
        order_id=original_invoice.order_id,
        parent_invoice_id=original_invoice.id,
        order_return_id=order_return.id,
        total_amount=refund_total,
        tax_amount=refund_tax,
        status="issued" # El abono ya implica "pagado/devuelto" per se en BBDD
    )
    db.add(rectifying_invoice)
    await db.flush()
    
    # 6. Clonar dirección
    if original_invoice.address:
        rectifying_address = InvoiceAddress(
            invoice_id=rectifying_invoice.id,
            address=original_invoice.address.address,
            city=original_invoice.address.city,
            province_id=original_invoice.address.province_id,
            country_id=original_invoice.address.country_id,
            postal_code=original_invoice.address.postal_code
        )
        db.add(rectifying_address)
        
    # 7. Clonar Items (También en negativo)
    for original_item in original_invoice.items:
        # Calcular proporciones en el futuro si es parcial
        rectifying_item = InvoiceItem(
            invoice_id=rectifying_invoice.id,
            product_id=original_item.product_id,
            variant_id=original_item.variant_id,
            product_name=original_item.product_name,
            quantity=original_item.quantity, # La cantidad se deja igual, el coste cambia
            unit_price=-abs(original_item.unit_price),
            tax_rate=original_item.tax_rate,
            tax_amount=-abs(original_item.tax_amount),
            total=-abs(original_item.total)
        )
        db.add(rectifying_item)
        
    await db.commit()
    await db.refresh(rectifying_invoice)
    
    return await get_invoice_by_id(db, rectifying_invoice.id)
