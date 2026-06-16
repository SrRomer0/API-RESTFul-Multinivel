from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from app.models.product import Product, ProductImage, ProductVariant, ProductStock, BundleLine, TaxType
from app.schemas.product import ProductCreate, ProductUpdate, BundleCreate, BundleUpdate, StockAdjustRequest, StockReserveRequest, CSVImportRequest, BulkImportResponse
from datetime import datetime
import csv
import io
from sqlalchemy.exc import IntegrityError


async def get_tax_for_user(db: AsyncSession, user, product: Product) -> Optional[dict]:
    """
    Calcula la info de IVA para un producto según el país de la dirección del usuario.

    - Si el usuario es None (anónimo) → devuelve None (sin IVA)
    - Si el usuario no tiene dirección → devuelve None
    - Usa el tax_type del producto (iva1/iva2/iva3) para escoger la tasa correcta del país.
    """
    if user is None:
        return None

    from app.models.user_address import UserAddress
    from app.models.country import Country

    # Buscar la primera dirección del usuario (billing > primary > cualquiera)
    address_result = await db.execute(
        select(UserAddress)
        .where(UserAddress.user_id == user.id)
        .where(UserAddress.deleted_at == None)
        .order_by(UserAddress.id)
        .limit(1)
    )
    address = address_result.scalars().first()

    if not address or not address.country_id:
        return None

    country = await db.get(Country, address.country_id)
    if not country:
        return None

    # Elegir la tasa según tax_type del producto
    tax_type = product.tax_type or TaxType.iva1
    if tax_type == TaxType.iva1:
        rate = country.iva1
    elif tax_type == TaxType.iva2:
        rate = country.iva2
    else:
        rate = country.iva3

    if rate is None:
        return None

    return {
        "country_code": country.code,
        "tax_label": country.abbreviation_iva or "IVA",
        "tax_rate": rate,
        "price_with_tax": round(product.base_price * (1 + rate / 100), 2),
    }


async def get_product(db: AsyncSession, product_id: int) -> Optional[Product]:
    result = await db.execute(
        select(Product)
        .options(
            selectinload(Product.images), 
            # Fix MissingGreenlet: Carga anticipada (eager) de attribute_values.
            # Evita peticiones bloqueantes (lazy load) cuando Pydantic serializa de forma síncrona.
            selectinload(Product.variants).selectinload(ProductVariant.attribute_values), 
            selectinload(Product.categories),
            selectinload(Product.bundles)  # Cargar bundle_lines para que aparezcan en la respuesta
        )
        .filter(Product.id == product_id, Product.is_active == True)
    )
    return result.scalar_one_or_none()
    

async def get_product_by_slug(db: AsyncSession, slug: str) -> Optional[Product]:
    result = await db.execute(
        select(Product).filter(Product.slug == slug, Product.is_active == True)
    )
    return result.scalar_one_or_none()


async def get_products_paginated(
    db: AsyncSession,
    page: int = 1,
    page_size: int = 10,
    search: Optional[str] = None,
    category_ids: Optional[List[int]] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
) -> List[Product]:
    offset = (page - 1) * page_size
    query = select(Product).options(
        selectinload(Product.images), 
        # Fix MissingGreenlet: Carga anticipada (eager) de attribute_values.
        # Evita peticiones bloqueantes (lazy load) cuando Pydantic serializa de forma síncrona.
        selectinload(Product.variants).selectinload(ProductVariant.attribute_values),
        selectinload(Product.bundles)  # Cargar bundle_lines
    )

    # Only active and published
    query = query.filter(Product.is_active == True, Product.is_published == True)

    if search:
        term = f"%{search}%"
        query = query.filter(or_(Product.name.ilike(term), Product.description.ilike(term), Product.sku.ilike(term)))

    if min_price is not None:
        query = query.filter(Product.base_price >= min_price)
    if max_price is not None:
        query = query.filter(Product.base_price <= max_price)

    # category filter (many-to-many) - simple approach
    if category_ids:
        query = query.filter(Product.categories.any(lambda c: c.id.in_(category_ids)))

    query = query.offset(offset).limit(page_size)
    result = await db.execute(query)
    return result.scalars().all()


async def create_product(db: AsyncSession, product: ProductCreate) -> Product:
    # Create main product
    product_data = product.dict(exclude={"images", "variants"}, exclude_none=True)
    db_product = Product(**product_data)
    db.add(db_product)
    await db.flush()

    # Images
    try:
        for img in product.images or []:
            db_img = ProductImage(product_id=db_product.id, url=img.url, alt=img.alt, order=img.order)
            db.add(db_img)
    except IntegrityError as e:
        print(f"[ERROR][create_product] {e}")
        await db.rollback()
        raise ValueError("Error al crear imágenes del producto")

    # Variants
    try:
        for var in product.variants or []:
            var_data = var.dict(exclude_none=True)
            db_var = ProductVariant(product_id=db_product.id, **var_data)
            db.add(db_var)
    except IntegrityError as e:
        print(f"[ERROR][create_product] {e}")
        await db.rollback()
        raise ValueError("Error al crear variantes del producto")

    try:
        await db.commit()
        # Fix MissingGreenlet: Retornar el producto recargado mediante get_product 
        # asegura la carga anticipada (eager) de todas sus relaciones.
        return await get_product(db, db_product.id)
    except IntegrityError as e:
        print(f"[ERROR][create_product] {e}")
        await db.rollback()
        raise ValueError("Error al guardar el producto")
        

async def create_bundle(db: AsyncSession, bundle: BundleCreate) -> Product:
    # Create main bundle product
    bundle_data = bundle.dict(exclude={"images", "variants", "bundle_lines"}, exclude_none=True)
    bundle_data["is_bundle"] = True
    db_bundle = Product(**bundle_data)
    db.add(db_bundle)
    await db.flush()

    # Images
    try:
        for img in bundle.images or []:
            db_img = ProductImage(product_id=db_bundle.id, url=img.url, alt=img.alt, order=img.order)
            db.add(db_img)
    except IntegrityError as e:
        print(f"[ERROR][create_bundle] {e}")
        await db.rollback()
        raise ValueError("Error al crear imágenes del bundle")

    # Bundle Lines
    try:
        calculated_price = 0.0
        calculated_cost = 0.0
        calculated_wholesale = 0.0
        for line in bundle.bundle_lines or []:
            db_line = BundleLine(
                bundle_product_id=db_bundle.id,
                product_id=line.product_id,
                variant_id=line.variant_id,
                quantity=line.quantity,
                line_price=line.line_price
            )
            db.add(db_line)

            # Cálculo automático de precio si no hay line_price
            if line.product_id:
                child_prod = await db.get(Product, line.product_id)
                if child_prod:
                    if line.line_price is not None:
                        calculated_price += line.line_price * line.quantity
                    else:
                        calculated_price += child_prod.base_price * line.quantity
                        
                    if child_prod.cost_price:
                        calculated_cost += child_prod.cost_price * line.quantity
                    if child_prod.wholesale_price:
                        calculated_wholesale += child_prod.wholesale_price * line.quantity
            elif line.line_price is not None:
                calculated_price += line.line_price * line.quantity

        # Asignar el precio calculado si el bundle viene a coste 0 o nulo
        if db_bundle.base_price == 0.0 and calculated_price > 0:
            db_bundle.base_price = calculated_price
            
        if db_bundle.cost_price is None and calculated_cost > 0:
            db_bundle.cost_price = calculated_cost
            
        if db_bundle.wholesale_price is None and calculated_wholesale > 0:
            db_bundle.wholesale_price = calculated_wholesale

    except IntegrityError as e:
        print(f"[ERROR][create_bundle] {e}")
        await db.rollback()
        raise ValueError("Error al crear líneas del bundle (asegúrate de que los productos existan)")

    try:
        await db.commit()
        # Fix MissingGreenlet: Retornar el producto recargado mediante get_product 
        # asegura la carga anticipada (eager) de todas sus relaciones.
        return await get_product(db, db_bundle.id)
    except IntegrityError as e:
        print(f"[ERROR][create_bundle] {e}")
        await db.rollback()
        raise ValueError("Error al guardar el bundle")


async def update_bundle(db: AsyncSession, bundle_id: int, bundle: BundleUpdate) -> Optional[Product]:
    # Obtenemos el bundle asegurándonos de cargar sus líneas actuales
    result = await db.execute(
        select(Product)
        .options(selectinload(Product.bundles))
        .filter(Product.id == bundle_id, Product.is_active == True, Product.is_bundle == True)
    )
    db_bundle = result.scalar_one_or_none()
    
    if not db_bundle:
        return None

    # Extraemos todos los datos actualizables
    update_data = bundle.dict(exclude_unset=True, exclude_none=True)
    
    # Reemplazo completo de componentes (Bundle Lines) si vienen en el payload
    if "bundle_lines" in update_data:
        lines_data = update_data.pop("bundle_lines")
        
        # Vaciamos la lista actual (gracias al 'delete-orphan' del modelo, SQLAlchemy las borrará)
        db_bundle.bundles.clear()
        
        calculated_price = 0.0
        calculated_cost = 0.0
        calculated_wholesale = 0.0
        # Al añadir las nuevas a la lista, SQLAlchemy gestiona crear los registros
        for line in lines_data:
            line_price_val = line.get("line_price")
            product_id_val = line.get("product_id")
            quantity_val = line.get("quantity", 1)

            db_line = BundleLine(
                bundle_product_id=db_bundle.id,
                product_id=product_id_val,
                variant_id=line.get("variant_id"),
                quantity=quantity_val,
                line_price=line_price_val
            )
            db_bundle.bundles.append(db_line)

            # Cálculo automático
            if product_id_val:
                child_prod = await db.get(Product, product_id_val)
                if child_prod:
                    if line_price_val is not None:
                        calculated_price += line_price_val * quantity_val
                    else:
                        calculated_price += child_prod.base_price * quantity_val
                        
                    if child_prod.cost_price:
                        calculated_cost += child_prod.cost_price * quantity_val
                    if child_prod.wholesale_price:
                        calculated_wholesale += child_prod.wholesale_price * quantity_val
            elif line_price_val is not None:
                calculated_price += line_price_val * quantity_val

        # Actualizar si no han definido otro o sigue a 0.0/None
        base_price_check = update_data.get("base_price", db_bundle.base_price)
        if base_price_check == 0.0 and calculated_price > 0:
            update_data["base_price"] = calculated_price
            
        cost_price_check = update_data.get("cost_price", db_bundle.cost_price)
        if cost_price_check is None and calculated_cost > 0:
            update_data["cost_price"] = calculated_cost
            
        wholesale_check = update_data.get("wholesale_price", db_bundle.wholesale_price)
        if wholesale_check is None and calculated_wholesale > 0:
            update_data["wholesale_price"] = calculated_wholesale

    # Limpiamos otras relaciones no compatibles en este endpoint (imágenes y variantes van por otro lado o se gestionan igual)
    relations = {"images", "variants"}
    for field in list(update_data.keys()):
        if field in relations:
            update_data.pop(field)

    # Actualizamos los campos base (nombre, precio, descripción...)
    for field, value in update_data.items():
        setattr(db_bundle, field, value)
        
    try:
        await db.commit()
        # Fix MissingGreenlet: Retornar el producto recargado mediante get_product 
        # asegura la carga anticipada (eager) de todas sus relaciones.
        return await get_product(db, bundle_id)
    except IntegrityError as e:
        print(f"[ERROR][update_bundle] {e}")
        await db.rollback()
        raise ValueError("Error al actualizar el bundle")


async def update_product(db: AsyncSession, product_id: int, product: ProductUpdate) -> Optional[Product]:
    db_product = await db.get(Product, product_id)
    if not db_product or not db_product.is_active:
        return None

    update_data = product.dict(exclude_unset=True, exclude_none=True)
    # Prevent updating relations here in an unsafe way; allow simple fields
    relations = {"images", "variants"}
    for field in list(update_data.keys()):
        if field in relations:
            update_data.pop(field)

    for field, value in update_data.items():
        setattr(db_product, field, value)
        
    try:
        await db.commit()
        # Fix MissingGreenlet: Retornar el producto recargado mediante get_product 
        # asegura la carga anticipada (eager) de todas sus relaciones.
        return await get_product(db, product_id)
    except IntegrityError as e:
        print(f"[ERROR][update_product] {e}")
        await db.rollback()
        raise ValueError("Error al actualizar el producto")

async def delete_product(db: AsyncSession, product_id: int) -> bool:
    db_product = await db.get(Product, product_id)
    if not db_product:
        return False
        
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_product)
    await db.commit()
    return True

async def adjust_stock(db: AsyncSession, req: StockAdjustRequest) -> ProductStock:
    """Adjust quantity for product/variant in a warehouse (positive or negative).
    Creates ProductStock row if not exists.
    """
    if not req.product_id and not req.variant_id:
        raise ValueError("product_id or variant_id required")

    # find existing stock row
    q = select(ProductStock).filter(ProductStock.warehouse_id == req.warehouse_id)
    if req.variant_id:
        q = q.filter(ProductStock.variant_id == req.variant_id)
    else:
        q = q.filter(ProductStock.product_id == req.product_id)

    result = await db.execute(q)
    stock = result.scalar_one_or_none()
    now = datetime.utcnow()
    if not stock:
        stock = ProductStock(
            product_id=req.product_id,
            variant_id=req.variant_id,
            warehouse_id=req.warehouse_id,
            quantity=req.quantity if req.quantity else 0,
            reserved=0,
            incoming=0,
            updated_at=now,
        )
        db.add(stock)
    else:
        stock.quantity = stock.quantity + req.quantity
        stock.updated_at = now

    await db.commit()
    await db.refresh(stock)
    return stock

async def reserve_stock(db: AsyncSession, req: StockReserveRequest) -> ProductStock:
    """Reserve quantity for order processing (increase reserved)."""
    if not req.product_id and not req.variant_id:
        raise ValueError("product_id or variant_id required")

    q = select(ProductStock).filter(ProductStock.warehouse_id == req.warehouse_id)
    if req.variant_id:
        q = q.filter(ProductStock.variant_id == req.variant_id)
    else:
        q = q.filter(ProductStock.product_id == req.product_id)

    result = await db.execute(q)
    stock = result.scalar_one_or_none()
    if not stock:
        raise ValueError("No stock record found for given identifiers")

    available = stock.quantity - stock.reserved
    if req.reserve_quantity > available:
        raise ValueError("Insufficient available stock to reserve")

    stock.reserved = stock.reserved + req.reserve_quantity
    stock.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(stock)
    return stock

async def bulk_import_from_csv(db: AsyncSession, csv_req: CSVImportRequest) -> BulkImportResponse:
    """Import products from CSV content. Columns: sku,name,base_price,stock,slug,category_ids(optional semicolon separated)"""
    reader = csv.DictReader(io.StringIO(csv_req.csv_content))
    imported = 0
    errors: List[str] = []
    for i, row in enumerate(reader, start=1):
        try:
            sku = (row.get('sku') or '').strip()
            name = (row.get('name') or '').strip()
            if not sku or not name:
                errors.append(f"Row {i}: missing sku or name")
                continue
            base_price = float(row.get('base_price') or 0)
            stock_val = int(float(row.get('stock') or 0))
            slug = (row.get('slug') or '').strip() or None
            category_ids_raw = (row.get('category_ids') or '').strip()
            category_ids = [int(x) for x in category_ids_raw.split(';') if x.strip()] if category_ids_raw else []

            # check existing
            existing = await db.execute(select(Product).filter(Product.sku == sku))
            product = existing.scalar_one_or_none()
            if product:
                # update minimal fields
                product.name = name
                product.base_price = base_price
                product.stock = stock_val
                if slug:
                    product.slug = slug
            else:
                product = Product(sku=sku, name=name, base_price=base_price, stock=stock_val, slug=slug, created_at=datetime.utcnow(), updated_at=None)
                db.add(product)
                await db.flush()

            # attach categories if provided
            if category_ids:
                # load Category lazily to avoid circular import at top
                from app.models.category import Category
                cats = await db.execute(select(Category).filter(Category.id.in_(category_ids)))
                cats_objs = cats.scalars().all()
                product.categories = cats_objs

            imported += 1
        except Exception as e:
            errors.append(f"Row {i}: {str(e)}")

    await db.commit()
    return BulkImportResponse(imported=imported, errors=errors)
