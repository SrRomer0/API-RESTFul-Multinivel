from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import select, func, or_
from datetime import datetime
import uuid

from app.models.product import Product
from app.models.order import Order, OrderItem
from app.models.product import ProductVariant, TaxType
from app.models.user_address import UserAddress
from app.models.country import Country
from app.models.province import Province
from app.models.customer import Customer
from app.models.user_profile import UserProfile
from app.schemas.order import OrderCreate, OrderUpdate
from app.schemas.pagination import PaginationParams


async def create_order(db: AsyncSession, order_in: OrderCreate) -> Order:
    """
    Crea un pedido desde un carrito.
    Calcula dinámicamente el precio real de cada producto desde la BD
    por motivos de seguridad.
    """
    
    # 0. Obtener país del cliente para cálculo de impuestos
    customer_db = await db.get(Customer, order_in.customer_id)
    if not customer_db:
        raise ValueError("Cliente no encontrado.")
        
    address_result = await db.execute(
        select(UserAddress)
        .where(UserAddress.user_id == customer_db.id)
        .where(UserAddress.deleted_at == None)
        .order_by(UserAddress.id)
    )
    user_addresses = address_result.scalars().all()
    
    if not user_addresses:
        raise ValueError("Debes tener una dirección asignada en tu perfil para realizar compras.")
        
    # Selección inteligente de Dirección de Envío usando el Enum AddressType de user_address
    shipping_address = None
    if order_in.shipping_address_id:
        shipping_address = next((a for a in user_addresses if a.id == order_in.shipping_address_id), None)
        if not shipping_address:
            raise ValueError(f"La dirección de envío seleccionada (ID {order_in.shipping_address_id}) no es válida o no te pertenece.")
    else:
        # Fallback 1: Buscar la que sea explícitamente "shipping"
        shipping_address = next((a for a in user_addresses if a.type_address and a.type_address.value == "shipping"), None)
        # Fallback 2: Buscar la que sea "primary"
        if not shipping_address:
            shipping_address = next((a for a in user_addresses if a.type_address and a.type_address.value == "primary"), None)
        # Fallback 3: La primera disponible
        if not shipping_address:
            shipping_address = user_addresses[0]

    # Selección inteligente de Dirección de Facturación
    billing_address = None
    if order_in.billing_address_id:
        billing_address = next((a for a in user_addresses if a.id == order_in.billing_address_id), None)
        if not billing_address:
            raise ValueError(f"La dirección de facturación seleccionada (ID {order_in.billing_address_id}) no es válida.")
    else:
        billing_address = shipping_address

    def validate_address(addr, name):
        if not addr.country_id:
            raise ValueError(f"Debes tener un país asignado en tu dirección de {name} para realizar compras y calcular impuestos.")
        if not addr.province_id:
            raise ValueError(f"Debes tener una provincia asignada en tu dirección de {name}.")
        if not addr.city or not str(addr.city).strip():
            raise ValueError(f"Debes indicar la ciudad en tu dirección de {name}.")
        if not addr.postal_code or not str(addr.postal_code).strip():
            raise ValueError(f"Debes indicar el código postal en tu dirección de {name}.")

    validate_address(shipping_address, "envío")
    if billing_address != shipping_address:
        validate_address(billing_address, "facturación")

    # Verificar que el usuario tenga un UserProfile creado
    profile_result = await db.execute(select(UserProfile).filter(UserProfile.user_id == customer_db.id))
    user_profile = profile_result.scalar_one_or_none()
    if not user_profile:
        raise ValueError("Debes completar tu perfil de usuario antes de realizar compras.")
        
    # Obtener relaciones para el texto de la dirección de envío y cálculo de impuestos
    country_db = await db.get(Country, shipping_address.country_id)
    if not country_db:
        raise ValueError("El país de tu dirección de envío no es válido.")

    province_db = await db.get(Province, shipping_address.province_id)
    province_name = province_db.name if province_db else ""

    # Determinar texto inmutable ignorando lo que haya puesto el user en los campos de texto del JSON
    formatted_shipping = f"{shipping_address.address}, {shipping_address.postal_code} {shipping_address.city}, {province_name}, {country_db.name}"
    
    if billing_address == shipping_address:
        formatted_billing = formatted_shipping
    else:
        b_country_db = await db.get(Country, billing_address.country_id)
        b_province_db = await db.get(Province, billing_address.province_id)
        b_prov_name = b_province_db.name if b_province_db else ""
        b_country_name = b_country_db.name if b_country_db else ""
        formatted_billing = f"{billing_address.address}, {billing_address.postal_code} {billing_address.city}, {b_prov_name}, {b_country_name}"

    final_shipping_address = formatted_shipping
    final_billing_address = formatted_billing
    final_payment_method = order_in.payment_method if order_in.payment_method else "unspecified"
    final_shipping_method = order_in.shipping_method if order_in.shipping_method else "standard"

    # 1. Generar número de pedido único (Ej: ORD-20231015-ABCD)
    date_str = datetime.utcnow().strftime("%Y%m%d")
    unique_id = str(uuid.uuid4()).split('-')[0].upper()
    order_number = f"ORD-{date_str}-{unique_id}"

    # 2. Inicializar el pedido MIENTRAS calculamos los totales (en MEMORIA)
    db_order = Order(
        order_number=order_number,
        customer_id=order_in.customer_id,
        shipping_address=final_shipping_address,
        shipping_address_id=shipping_address.id if shipping_address else None,
        billing_address=final_billing_address,
        billing_address_id=billing_address.id if billing_address else None,
        payment_method=final_payment_method,
        shipping_method=final_shipping_method,
        notes=order_in.notes,
        status="pending",
        payment_status="pending",
        total_amount=0.0, 
        tax_amount=0.0
    )
    
    # NO añadimos db_order a la sesión aquí para evitar que SQLAlchemy (autoflush)
    # haga un INSERT prematuro cuando lanzamos las queries de selección dentro del bucle.
    
    calculated_subtotal = 0.0
    calculated_tax = 0.0

    # 3. Procesar cada ítem del carrito validando precios de BD
    for item_in in order_in.items:
        
        # Buscar el producto real en la base de datos (y sus componentes por si es un bundle)
        result = await db.execute(
            select(Product)
            .options(selectinload(Product.bundles))
            .filter(Product.id == item_in.product_id)
        )
        product_db = result.scalar_one_or_none()
        
        if not product_db:
            raise ValueError(f"El producto con ID {item_in.product_id} no existe.")
            
        if not product_db.is_active or not product_db.is_published:
            raise ValueError(f"El producto '{product_db.name}' no está disponible para la compra.")
            
        # Determinar el precio a aplicar (Precio base vs variante)
        unit_price = product_db.base_price
        
        # Manejo de stock y deducciones
        if product_db.is_bundle:
            # Si es un pack, comprobar y descontar stock de todos sus componentes
            for line in product_db.bundles:
                required_qty = line.quantity * item_in.quantity
                
                if line.variant_id:
                    v_res = await db.execute(select(ProductVariant).filter(ProductVariant.id == line.variant_id))
                    var_db = v_res.scalar_one_or_none()
                    if not var_db or var_db.stock_available < required_qty:
                        raise ValueError(f"Stock insuficiente para un componente del pack '{product_db.name}' (Variante requería {required_qty}).")
                elif line.product_id:
                    p_res = await db.execute(select(Product).filter(Product.id == line.product_id))
                    p_db = p_res.scalar_one_or_none()
                    if not p_db or p_db.stock_available < required_qty:
                        p_name = p_db.name if p_db else f"ID {line.product_id}"
                        raise ValueError(f"Stock insuficiente para un componente del pack '{product_db.name}': falta '{p_name}'.")
        else:
            # Si NO es un pack (producto normal)
            if item_in.variant_id:
                var_result = await db.execute(select(ProductVariant).filter(ProductVariant.id == item_in.variant_id))
                variant_db = var_result.scalar_one_or_none()
                if not variant_db:
                     raise ValueError(f"La variante de producto elegida no existe.")
                     
                if variant_db.stock_available < item_in.quantity:
                    raise ValueError(f"Stock insuficiente para la variante de '{product_db.name}'.")
                     
                # Si la variante tiene su propio precio sobreescribe el base
                if variant_db.price is not None:
                    unit_price = variant_db.price
            else:
                if product_db.stock_available < item_in.quantity:
                    raise ValueError(f"Stock insuficiente para el producto '{product_db.name}'.")

        # Calcular impuestos según país y tax_type
        tax_type_val = product_db.tax_type or TaxType.iva1.value
        rate = 0.0
        if tax_type_val == TaxType.iva1.value:
            rate = country_db.iva1 or 0.0
        elif tax_type_val == TaxType.iva2.value:
            rate = country_db.iva2 or 0.0
        else:
            rate = country_db.iva3 or 0.0

        # Calcular totales para esta línea del ticket
        line_subtotal = round(unit_price * item_in.quantity, 2)
        line_tax = round(line_subtotal * (rate / 100), 2)
        
        calculated_subtotal += line_subtotal
        calculated_tax += line_tax
        
        # Crear la línea del pedido DE LA BASE DE DATOS con el precio CONGELADO 
        db_order_item = OrderItem(
            product_id=item_in.product_id,
            variant_id=item_in.variant_id,
            quantity=item_in.quantity,
            price=round(unit_price, 2),     # PRECIO SEGURO Y CONGELADO
            tax_rate=rate,                  # TASA CONGELADA
            tax_amount=line_tax,            # IMPUESTO LÍNEA CONGELADO
            total=line_subtotal             # TOTAL SEGURO Y CONGELADO (subtotal)
        )
        # Añadimos la relación del item puramente en memoria al padre
        db_order.items.append(db_order_item)
    
    # 4. Asignar el total real seguro al pedido y guardar todo TODO JUNTO AL FINAL
    db_order.tax_amount = round(calculated_tax, 2)
    db_order.total_amount = round(calculated_subtotal + calculated_tax + (db_order.shipping_cost or 0.0), 2)
    
    # Ahora sí, vertemos el bloque gigante a la base de datos de 1 solo golpe de INSERT
    db.add(db_order)
    await db.commit()
    await db.refresh(db_order)
    
    # 5. Cargar las relaciones para devolvérselas a Pydantic
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == db_order.id)
    )
    
    return result.scalar_one()


async def get_order_by_id(db: AsyncSession, order_id: int) -> Optional[Order]:
    """Obtener un pedido específico con todos sus items cargados"""
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .filter(Order.id == order_id)
    )
    return result.scalar_one_or_none()


async def get_orders_by_customer(db: AsyncSession, customer_id: int) -> List[Order]:
    """Lista el historial de pedidos de un cliente concreto"""
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.items))
        .filter(Order.customer_id == customer_id)
        .order_by(Order.created_at.desc())
    )
    return result.scalars().all()


async def get_orders_paginated(db: AsyncSession, pagination: PaginationParams) -> List[Order]:
    """Obtener lista de pedidos con filtros y paginación usando PaginationParams"""
    query = select(Order).options(selectinload(Order.items))

    # Filtros dinámicos al estilo categoy.py y product.py
    if pagination.filters:
        for f in pagination.filters:
            field = getattr(Order, f.field, None)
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
                elif f.operator == "in":
                    query = query.filter(field.in_(f.value))

    # Búsqueda general por número de pedido o notas
    if pagination.search and pagination.search_fields:
        search_term = f"%{pagination.search}%"
        search_filters = [getattr(Order, field).ilike(search_term) 
                          for field in pagination.search_fields if hasattr(Order, field)]
        if search_filters:
            query = query.filter(or_(*search_filters))

    # Ordenamiento
    valid_order_fields = {
        "id": Order.id,
        "order_number": Order.order_number,
        "customer_id": Order.customer_id,
        "status": Order.status,
        "total_amount": Order.total_amount,
        "created_at": Order.created_at,
    }
    order_field = valid_order_fields.get(pagination.order_by, Order.created_at)
    if pagination.order_dir and pagination.order_dir.lower() == "desc":
        query = query.order_by(order_field.desc())
    else:
        query = query.order_by(order_field.asc())

    # Paginación
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())

    result = await db.execute(query)
    return result.scalars().unique().all()


async def get_orders_count_paginated(db: AsyncSession, pagination: PaginationParams) -> int:
    """Obtener conteo de pedidos con filtros usando PaginationParams"""
    query = select(func.count(Order.id))
    
    # Filtros dinámicos
    if pagination.filters:
        for f in pagination.filters:
            field = getattr(Order, f.field, None)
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
                elif f.operator == "in":
                    query = query.filter(field.in_(f.value))

    # Búsqueda general
    if pagination.search and pagination.search_fields:
        search_term = f"%{pagination.search}%"
        search_filters = [getattr(Order, field).ilike(search_term) 
                          for field in pagination.search_fields if hasattr(Order, field)]
        if search_filters:
            query = query.filter(or_(*search_filters))
            
    result = await db.execute(query)
    return result.scalar_one()


async def update_order(
    db: AsyncSession, 
    order_id: int, 
    order_update: OrderUpdate
) -> Optional[Order]:
    """
    Actualización parcial del pedido 
    """
    db_order = await get_order_by_id(db, order_id)
    if not db_order:
        return None
        
    update_data = order_update.dict(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(db_order, field, value)
        
    db_order.updated_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(db_order)
    
    return db_order


async def delete_order(db: AsyncSession, order_id: int) -> bool:
    """Eliminar o cancelar un pedido (soft delete)"""
    db_order = await get_order_by_id(db, order_id)
    if not db_order:
        return False
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos y pone status="cancelled")
    await db.delete(db_order)
    await db.commit()
    return True

from app.models.order import OrderReturn
# Importación diferida o estructurada para evitar dependencias circulares si las hubiera,
# pero en crud/order.py podemos importar de crud/invoice.py
from app.crud.invoice import generate_rectifying_invoice

async def process_order_return_approval(db: AsyncSession, order_return_id: int) -> OrderReturn:
    """
    Aprueba una devolución de pedido y ejecuta los efectos colaterales legales:
    - Genera factura rectificativa (Abono).
    - Puede reponer stock (idealmente).
    """
    result = await db.execute(select(OrderReturn).filter(OrderReturn.id == order_return_id))
    order_return = result.scalar_one_or_none()
    
    if not order_return:
        raise ValueError("Devolución no encontrada.")
        
    if order_return.status == "approved":
        raise ValueError("Esta devolución ya está aprobada.")
        
    order_return.status = "approved"
    await db.flush() # Guardar el status para que pase las validaciones de factura

    try:
        # Generamos la factura rectificativa (Abono) en BBDD
        await generate_rectifying_invoice(db, order_return_id=order_return.id)
    except Exception as e:
        # Si falla (ej. no había factura original), revertimos la devolución por seguridad
        await db.rollback()
        raise ValueError(f"Fallo al procesar abono: {str(e)}")
        
    await db.commit()
    await db.refresh(order_return)
    
    return order_return