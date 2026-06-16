from pydantic import BaseModel, Field, validator
from typing import Optional, List, Any
from datetime import datetime, timezone
from enum import IntEnum
import re


class TaxTypeEnum(IntEnum):
    iva1 = 1  # Tipo general
    iva2 = 2  # Tipo reducido
    iva3 = 3  # Tipo superreducido


class TaxInfo(BaseModel):
    """Información de impuesto calculada dinámicamente según país del cliente."""
    country_code: Optional[str] = None
    tax_label: Optional[str] = None       # "IVA", "VAT", "TVA"
    tax_rate: Optional[float] = None      # 21.0 (porcentaje)
    price_with_tax: Optional[float] = None  # base_price * (1 + tax_rate/100)

class ProductImageBase(BaseModel):
    url: str = Field(..., description="Image URL")
    alt: Optional[str] = None
    order: Optional[int] = 0

class ProductImageCreate(ProductImageBase):
    pass

class ProductImage(ProductImageBase):
    id: int
    created_at: Optional[datetime]

    class Config:
        from_attributes = True

class ProductAttributeValue(BaseModel):
    id: Optional[int]
    attribute_id: Optional[int]
    value: str

class ProductVariantBase(BaseModel):
    sku: str
    name: Optional[str] = None
    price: Optional[float] = None
    cost_price: Optional[float] = None
    is_active: Optional[bool] = True
    attribute_values: Optional[List[ProductAttributeValue]] = []

class ProductVariantCreate(ProductVariantBase):
    pass

class ProductVariant(ProductVariantBase):
    id: int
    stock: int = 0
    stock_available: int = 0
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class ProductBase(BaseModel):
    sku: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    short_description: Optional[str] = None
    description: Optional[str] = None
    base_price: float = 0.0
    cost_price: Optional[float] = None
    wholesale_price: Optional[float] = None
    tax_type: Optional[TaxTypeEnum] = TaxTypeEnum.iva1  # Tasa IVA a aplicar (la elige el admin)
    stock: Optional[int] = 0
    is_active: Optional[bool] = True
    is_published: Optional[bool] = False
    is_bundle: Optional[bool] = False
    slug: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    tags: Optional[str] = None
    meta_seo: Optional[dict] = None
    launch_date: Optional[datetime] = None

    images: Optional[List[ProductImageCreate]] = []
    variants: Optional[List[ProductVariantCreate]] = []

    @validator('slug')
    def validate_slug(cls, v):
        if v and not re.match(r'^[a-z0-9-]+$', v):
            raise ValueError('Slug must contain only lowercase letters, numbers and hyphens')
        return v

    @validator('launch_date')
    def convert_launch_date_to_naive(cls, v):
        """Convertir datetime aware a naive en UTC para SQLAlchemy"""
        if v and v.tzinfo:
            return v.astimezone(timezone.utc).replace(tzinfo=None)
        return v

class ProductCreate(ProductBase):
    pass

class ProductUpdate(BaseModel):
    name: Optional[str] = None
    short_description: Optional[str] = None
    description: Optional[str] = None
    base_price: Optional[float] = None
    cost_price: Optional[float] = None
    wholesale_price: Optional[float] = None
    tax_type: Optional[TaxTypeEnum] = None  # El admin puede cambiar la tasa IVA
    stock: Optional[int] = None
    is_active: Optional[bool] = None
    is_published: Optional[bool] = None
    is_bundle: Optional[bool] = None
    slug: Optional[str] = None
    weight: Optional[float] = None
    dimensions: Optional[str] = None
    tags: Optional[str] = None
    meta_seo: Optional[dict] = None
    launch_date: Optional[datetime] = None

    images: Optional[List[ProductImageCreate]] = None
    variants: Optional[List[ProductVariantCreate]] = None

    @validator('slug')
    def validate_slug(cls, v):
        if v and not re.match(r'^[a-z0-9-]+$', v):
            raise ValueError('Slug must contain only lowercase letters, numbers and hyphens')
        return v

    @validator('launch_date')
    def convert_launch_date_to_naive(cls, v):
        """Convertir datetime aware a naive en UTC para SQLAlchemy"""
        if v and v.tzinfo:
            return v.astimezone(timezone.utc).replace(tzinfo=None)
        return v

class ProductInDBBase(ProductBase):
    id: int
    stock_available: int = 0
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class BundleLineBase(BaseModel):
    product_id: Optional[int] = None
    variant_id: Optional[int] = None
    quantity: int = Field(default=1, gt=0)
    line_price: Optional[float] = None

class BundleLineCreate(BundleLineBase):
    pass

class BundleLineUpdate(BaseModel):
    quantity: Optional[int] = None
    line_price: Optional[float] = None

class BundleLineInDBBase(BundleLineBase):
    id: int
    bundle_product_id: int

    class Config:
        from_attributes = True

class BundleLine(BundleLineInDBBase):
    pass

class Product(ProductInDBBase):
    images: List[ProductImage] = []
    variants: List[ProductVariant] = []
    bundle_lines: List[BundleLine] = []

    class Config:
        from_attributes = True


class ProductWithTax(Product):
    """Extiende Product con el precio calculado con IVA según país del cliente."""
    tax_info: Optional[TaxInfo] = None

    class Config:
        from_attributes = True

# --- Stock-related schemas ---
class ProductStock(BaseModel):
    id: int
    product_id: Optional[int]
    variant_id: Optional[int]
    warehouse_id: int
    quantity: int
    reserved: int
    incoming: int
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class StockAdjustRequest(BaseModel):
    warehouse_id: int
    product_id: Optional[int]
    variant_id: Optional[int]
    quantity: int = Field(..., description="Positive to increase, negative to decrease")
    reason: Optional[str] = None

class StockReserveRequest(BaseModel):
    warehouse_id: int
    variant_id: Optional[int]
    product_id: Optional[int]
    reserve_quantity: int = Field(..., gt=0)
    order_reference: Optional[str] = None

class BulkImportResponse(BaseModel):
    imported: int
    errors: List[str] = []

class CSVImportRequest(BaseModel):
    csv_content: str = Field(..., description="Raw CSV content (UTF-8). Columns: sku,name,base_price,stock,slug,category_ids(optional)")

# Bundle schemas
class BundleCreate(ProductCreate):
    is_bundle: bool = True
    bundle_lines: List[BundleLineCreate] = []
    variants: Optional[List[Any]] = Field(default=[], exclude=True)

class BundleUpdate(ProductUpdate):
    is_bundle: Optional[bool] = None
    bundle_lines: Optional[List[BundleLineCreate]] = None
    variants: Optional[List[Any]] = Field(default=None, exclude=True)
