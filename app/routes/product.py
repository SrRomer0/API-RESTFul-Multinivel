from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_active_user, get_optional_user
from app.models.user import User
from app.crud import product as crud_product
from app.schemas.product import (
    Product as ProductSchema,
    ProductCreate,
    ProductUpdate,
    BundleCreate,
    BundleUpdate,
    ProductWithTax,
    TaxInfo,
)
from app.schemas.product import StockAdjustRequest, StockReserveRequest, CSVImportRequest, BulkImportResponse
from app.schemas.pagination import PaginatedResponse

router = APIRouter()


async def _attach_tax(db, product, user) -> ProductWithTax:
    """Helper: toma un Product ORM y devuelve ProductWithTax con tax_info calculado."""
    tax_data = await crud_product.get_tax_for_user(db, user, product)
    result = ProductWithTax.from_orm(product)
    if tax_data:
        result.tax_info = TaxInfo(**tax_data)
    return result


@router.get("/", response_model=List[ProductWithTax])
async def read_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> List[ProductWithTax]:
    """Endpoint público para listar productos. Incluye tax_info si el usuario está autenticado."""
    products = await crud_product.get_products_paginated(
        db=db,
        page=page,
        page_size=page_size,
        search=search,
        min_price=min_price,
        max_price=max_price,
    )
    return [await _attach_tax(db, p, current_user) for p in products]


@router.get("/{product_id}", response_model=ProductWithTax)
async def read_product(
    product_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> ProductWithTax:
    """Endpoint público para obtener un producto por ID. Incluye tax_info si el usuario está autenticado."""
    db_product = await crud_product.get_product(db, product_id=product_id)
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    return await _attach_tax(db, db_product, current_user)

@router.post("/", response_model=ProductSchema, status_code=status.HTTP_201_CREATED)
async def create_product(
    *,
    db: AsyncSession = Depends(get_db),
    product_in: ProductCreate,
    current_user: User = Depends(get_current_active_user)
) -> ProductSchema:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear productos")
    return await crud_product.create_product(db=db, product=product_in)

@router.put("/{product_id}", response_model=ProductSchema)
async def update_product(
    *,
    db: AsyncSession = Depends(get_db),
    product_id: int,
    product_in: ProductUpdate,
    current_user: User = Depends(get_current_active_user)
) -> ProductSchema:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar productos")
    db_product = await crud_product.update_product(db, product_id=product_id, product=product_in)
    if not db_product:
        raise HTTPException(status_code=404, detail="Product not found")
    return db_product

@router.post("/bundle", response_model=ProductSchema, status_code=status.HTTP_201_CREATED)
async def create_bundle(
    *,
    db: AsyncSession = Depends(get_db),
    bundle_in: BundleCreate,
    current_user: User = Depends(get_current_active_user)
) -> ProductSchema:
    """Endpoint de administrador para crear un nuevo paquete de productos."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear bundles")
    try:
        return await crud_product.create_bundle(db=db, bundle=bundle_in)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/bundle/{bundle_id}", response_model=ProductSchema)
async def update_bundle(
    *,
    db: AsyncSession = Depends(get_db),
    bundle_id: int,
    bundle_in: BundleUpdate,
    current_user: User = Depends(get_current_active_user)
) -> ProductSchema:
    """Endpoint de administrador para actualizar un paquete de productos existente y sus líneas."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para actualizar bundles")
    try:
        db_bundle = await crud_product.update_bundle(db, bundle_id=bundle_id, bundle=bundle_in)
        if not db_bundle:
            raise HTTPException(status_code=404, detail="Bundle not found")
        return db_bundle
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    *,
    db: AsyncSession = Depends(get_db),
    product_id: int,
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para eliminar productos")
    success = await crud_product.delete_product(db, product_id=product_id)
    if not success:
        raise HTTPException(status_code=404, detail="Product not found")
    return None

@router.post("/stock/adjust", response_model=object)
async def adjust_stock(
    *,
    db: AsyncSession = Depends(get_db),
    req: StockAdjustRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Endpoint de administrador para ajustar el stock en un almacén."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para ajustar stock")
    try:
        stock = await crud_product.adjust_stock(db, req)
        return {"status": "ok", "stock_id": stock.id, "quantity": stock.quantity}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/stock/reserve", response_model=object)
async def reserve_stock(
    *,
    db: AsyncSession = Depends(get_db),
    req: StockReserveRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Endpoint de administrador para reservar stock para un pedido."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para reservar stock")
    try:
        stock = await crud_product.reserve_stock(db, req)
        return {"status": "ok", "stock_id": stock.id, "reserved": stock.reserved}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/import/csv", response_model=BulkImportResponse)
async def import_products_csv(
    *,
    db: AsyncSession = Depends(get_db),
    req: CSVImportRequest,
    current_user: User = Depends(get_current_active_user)
) -> BulkImportResponse:
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para importar productos")
    res = await crud_product.bulk_import_from_csv(db, req)
    return res
