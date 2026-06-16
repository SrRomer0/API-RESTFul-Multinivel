import enum
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Table,
    JSON,
    Enum as SAEnum,
)
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.models.base import SoftDeleteMixin


class TaxType(enum.IntEnum):
    """Selecciona qué tasa de IVA de la tabla de países se aplica a este producto."""
    iva1 = 1  # Tipo general (default)
    iva2 = 2  # Tipo reducido
    iva3 = 3  # Tipo superreducido

# Tabla de asociación producto <-> categoría (muchos a muchos)
product_categories = Table(
    "product_categories",
    Base.metadata,
    Column("product_id", Integer, ForeignKey("products.id"), primary_key=True),
    Column("category_id", Integer, ForeignKey("categories.id"), primary_key=True),
)


class Product(SoftDeleteMixin, Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False, index=True)
    short_description = Column(String, nullable=True)
    description = Column(Text, nullable=True)

    base_price = Column(Float, nullable=False, default=0.0)
    cost_price = Column(Float, nullable=True)
    wholesale_price = Column(Float, nullable=True)

    # Tipo de IVA (1=general, 2=reducido, 3=superreducido)
    # Usamos Integer puro para evitar que SAEnum intente forzar nombres de enum
    tax_type = Column(
        Integer,
        nullable=True,
        default=TaxType.iva1.value,
        server_default="1" # Valor general por defecto a nivel BD
    )

    # stock is kept per warehouse/variant; this field can be a quick aggregate
    stock = Column(Integer, default=0, nullable=False)

    is_published = Column(Boolean, default=False, nullable=False)
    is_bundle = Column(Boolean, default=False, nullable=False)

    slug = Column(String, nullable=True, unique=True, index=True)

    weight = Column(Float, nullable=True)
    dimensions = Column(String, nullable=True)  # e.g. "10x5x2"

    tags = Column(String, nullable=True)  # comma-separated tags
    meta_seo = Column(JSON, nullable=True)

    launch_date = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    categories = relationship("Category", secondary=product_categories, back_populates="products")
    images = relationship("ProductImage", back_populates="product", cascade="all, delete-orphan")
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    bundles = relationship(
        "BundleLine",
        back_populates="bundle_product",
        cascade="all, delete-orphan",
        foreign_keys="BundleLine.bundle_product_id"  # Ajusta el nombre según tu modelo real
    )

    @property
    def bundle_lines(self):
        """Propiedad para que Pydantic serialice la relación 'bundles' bajo el nombre 'bundle_lines'."""
        return self.bundles

    def __repr__(self):
        return f"<Product(id={self.id}, sku={self.sku}, name={self.name})>"


class ProductImage(SoftDeleteMixin, Base):
    __tablename__ = "product_images"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    url = Column(String, nullable=False)
    alt = Column(String, nullable=True)
    order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="images")


class ProductAttribute(SoftDeleteMixin, Base):
    __tablename__ = "product_attributes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)  # e.g. Size, Color
    slug = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    values = relationship("ProductAttributeValue", back_populates="attribute", cascade="all, delete-orphan")


class ProductAttributeValue(SoftDeleteMixin, Base):
    __tablename__ = "product_attribute_values"

    id = Column(Integer, primary_key=True, index=True)
    attribute_id = Column(Integer, ForeignKey("product_attributes.id"), nullable=False)
    value = Column(String, nullable=False, index=True)  # e.g. "M", "Red"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    attribute = relationship("ProductAttribute", back_populates="values")


# Association table between variant and attribute value (many-to-many)
variant_attribute_values = Table(
    "variant_attribute_values",
    Base.metadata,
    Column("variant_id", Integer, ForeignKey("product_variants.id"), primary_key=True),
    Column("attribute_value_id", Integer, ForeignKey("product_attribute_values.id"), primary_key=True),
)


class ProductVariant(SoftDeleteMixin, Base):
    __tablename__ = "product_variants"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)

    sku = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=True)

    price = Column(Float, nullable=True)
    cost_price = Column(Float, nullable=True)

    # stock is kept per warehouse; this is an aggregate
    stock = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    product = relationship("Product", back_populates="variants")
    attribute_values = relationship("ProductAttributeValue", secondary=variant_attribute_values)
    stocks = relationship("ProductStock", back_populates="variant", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ProductVariant(id={self.id}, sku={self.sku})>"


class ProductStock(SoftDeleteMixin, Base):
    __tablename__ = "product_stocks"

    id = Column(Integer, primary_key=True, index=True)
    # Either product_id (for product-level stock) or variant_id (for variant-level stock)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id"), nullable=True)
    warehouse_id = Column(Integer, ForeignKey("warehouses.id"), nullable=False)

    quantity = Column(Integer, default=0, nullable=False)
    reserved = Column(Integer, default=0, nullable=False)
    incoming = Column(Integer, default=0, nullable=False)

    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    product = relationship("Product")
    variant = relationship("ProductVariant", back_populates="stocks")
    warehouse = relationship("Warehouse")


class BundleLine(SoftDeleteMixin, Base):
    __tablename__ = "bundle_lines"

    id = Column(Integer, primary_key=True, index=True)
    bundle_product_id = Column(Integer, ForeignKey("products.id"), nullable=False)

    # a bundle line can reference either a product or a variant of a product
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id"), nullable=True)

    quantity = Column(Integer, default=1, nullable=False)

    # optional price override for this line within the bundle
    line_price = Column(Float, nullable=True)

    bundle_product = relationship("Product", foreign_keys=[bundle_product_id], back_populates="bundles")
    product = relationship("Product", foreign_keys=[product_id])
    variant = relationship("ProductVariant", foreign_keys=[variant_id])

    def __repr__(self):
        return f"<BundleLine(bundle_id={self.bundle_product_id}, product={self.product_id}, variant={self.variant_id})>"


# -- Propiedades de Stock Calculadas --
from app.models.order import OrderItem, Order, OrderStatus
from sqlalchemy import select, func
from sqlalchemy.orm import column_property

# Product: cálculo de stock_available
# Ventas directas del producto (sin variantes)
sold_direct = (
    select(func.coalesce(func.sum(OrderItem.quantity), 0))
    .join(Order, Order.id == OrderItem.order_id)
    .where(
        OrderItem.product_id == Product.id,
        OrderItem.variant_id.is_(None),
        Order.status.in_([
            OrderStatus.PENDING.value, 
            OrderStatus.PROCESSING.value, 
            OrderStatus.PAID.value, 
            OrderStatus.SHIPPED.value, 
            OrderStatus.DELIVERED.value
        ])
    ).correlate(Product).scalar_subquery()
)

# Ventas del producto como parte de un "pack" o bundle
sold_via_bundle = (
    select(func.coalesce(func.sum(BundleLine.quantity * OrderItem.quantity), 0))
    .select_from(OrderItem)
    .join(Order, Order.id == OrderItem.order_id)
    .join(BundleLine, BundleLine.bundle_product_id == OrderItem.product_id)
    .where(
        BundleLine.product_id == Product.id,
        Order.status.in_([
            OrderStatus.PENDING.value, 
            OrderStatus.PROCESSING.value, 
            OrderStatus.PAID.value, 
            OrderStatus.SHIPPED.value, 
            OrderStatus.DELIVERED.value
        ])
    ).correlate(Product).scalar_subquery()
)

Product.stock_available = column_property(
    func.greatest(0, Product.stock - (sold_direct + sold_via_bundle))
)

# ProductVariant: cálculo de stock_available
# Ventas directas de esta variante específica
sold_variant_direct = (
    select(func.coalesce(func.sum(OrderItem.quantity), 0))
    .join(Order, Order.id == OrderItem.order_id)
    .where(
        OrderItem.variant_id == ProductVariant.id,
        Order.status.in_([
            OrderStatus.PENDING.value, 
            OrderStatus.PROCESSING.value, 
            OrderStatus.PAID.value, 
            OrderStatus.SHIPPED.value, 
            OrderStatus.DELIVERED.value
        ])
    ).correlate(ProductVariant).scalar_subquery()
)

# Ventas de esta variante como parte de un "pack" o bundle
sold_variant_via_bundle = (
    select(func.coalesce(func.sum(BundleLine.quantity * OrderItem.quantity), 0))
    .select_from(OrderItem)
    .join(Order, Order.id == OrderItem.order_id)
    .join(BundleLine, BundleLine.bundle_product_id == OrderItem.product_id)
    .where(
        BundleLine.variant_id == ProductVariant.id,
        Order.status.in_([
            OrderStatus.PENDING.value, 
            OrderStatus.PROCESSING.value, 
            OrderStatus.PAID.value, 
            OrderStatus.SHIPPED.value, 
            OrderStatus.DELIVERED.value
        ])
    ).correlate(ProductVariant).scalar_subquery()
)

ProductVariant.stock_available = column_property(
    func.greatest(0, ProductVariant.stock - (sold_variant_direct + sold_variant_via_bundle))
)
