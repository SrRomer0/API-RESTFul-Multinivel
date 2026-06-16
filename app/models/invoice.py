from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class InvoiceType(str, enum.Enum):
    STANDARD = "standard"
    RECTIFYING = "rectifying"

class Invoice(SoftDeleteMixin, Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(50), unique=True, index=True, nullable=False) # consecutivo_factura
    invoice_type = Column(String(20), default=InvoiceType.STANDARD.value)
    issue_date = Column(DateTime, default=datetime.utcnow) # fecha_emision
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=True) # por si el pedido se elimina eventualmente
    
    parent_invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    order_return_id = Column(Integer, ForeignKey("order_returns.id"), nullable=True)
    
    total_amount = Column(Float, nullable=False, default=0.0)
    tax_amount = Column(Float, nullable=False, default=0.0)
    status = Column(String(20), default="issued") # emitida (issued), pagada (paid), cancelada (cancelled)
    
    # Relaciones
    user = relationship("User", backref="invoices")
    order = relationship("Order", back_populates="invoices")
    address = relationship("InvoiceAddress", back_populates="invoice", uselist=False)
    items = relationship("InvoiceItem", back_populates="invoice")
    parent_invoice = relationship("Invoice", remote_side=[id], backref="child_invoices")
    order_return = relationship("OrderReturn", backref="rectifying_invoices")

class InvoiceAddress(SoftDeleteMixin, Base):
    __tablename__ = "invoice_addresses"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), unique=True, nullable=False)
    
    # Datos copiados exactos de user_address en el momento de facturar
    address = Column(String, nullable=False)
    city = Column(String, nullable=True)
    province_id = Column(Integer, ForeignKey("province.id"), nullable=True)
    country_id = Column(Integer, ForeignKey("country.id"), nullable=True)
    postal_code = Column(String, nullable=True)
    
    # Conservamos relaciones por si se necesita consultar el modelo País/Provincia real
    invoice = relationship("Invoice", back_populates="address")
    province = relationship("Province")
    country = relationship("Country")

class InvoiceItem(SoftDeleteMixin, Base):
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False)
    
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    variant_id = Column(Integer, ForeignKey("product_variants.id"), nullable=True)
    
    # Guardamos un nombre estático por si el producto original es borrado o renombrado en el futuro
    product_name = Column(String, nullable=False)
    
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    tax_rate = Column(Float, default=0.0)
    tax_amount = Column(Float, default=0.0)
    total = Column(Float, nullable=False)
    
    # Relaciones
    invoice = relationship("Invoice", back_populates="items")
    product = relationship("Product")
    variant = relationship("ProductVariant")
