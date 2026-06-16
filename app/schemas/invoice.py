from typing import Optional, List
from pydantic import BaseModel, ConfigDict
from datetime import datetime

class InvoiceAddressBase(BaseModel):
    address: str
    city: Optional[str] = None
    province_id: Optional[int] = None
    country_id: Optional[int] = None
    postal_code: Optional[str] = None

class InvoiceAddressResponse(InvoiceAddressBase):
    id: int
    invoice_id: int
    
    model_config = ConfigDict(from_attributes=True)

class InvoiceItemBase(BaseModel):
    product_id: Optional[int] = None
    variant_id: Optional[int] = None
    product_name: str
    quantity: int
    unit_price: float
    tax_rate: float
    tax_amount: float
    total: float

class InvoiceItemResponse(InvoiceItemBase):
    id: int
    invoice_id: int
    
    model_config = ConfigDict(from_attributes=True)

class InvoiceBase(BaseModel):
    invoice_number: str
    invoice_type: str = "standard"
    issue_date: datetime
    user_id: int
    order_id: Optional[int] = None
    parent_invoice_id: Optional[int] = None
    order_return_id: Optional[int] = None
    total_amount: float
    tax_amount: float
    status: str

# Usado para leer la lista de facturas extrayendo solo los datos más relevantes
class InvoiceResponse(InvoiceBase):
    id: int
    
    model_config = ConfigDict(from_attributes=True)

# Usado para enviar el detalle o desglose completo de una factura
class InvoiceDetailResponse(InvoiceResponse):
    address: Optional[InvoiceAddressResponse] = None
    items: List[InvoiceItemResponse] = []
