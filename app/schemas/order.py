from pydantic import BaseModel, Field, validator
from typing import Optional, List, Literal
from datetime import datetime
from app.models.order import OrderStatus, PaymentStatus

# -------------------------------------------------------------------
# 1. ESQUEMAS PARA LOS ÍTEMS DEL PEDIDO (Order Items)
# -------------------------------------------------------------------
class OrderItemBase(BaseModel):
    product_id: int
    variant_id: Optional[int] = None
    quantity: int = Field(..., gt=0, description="Cantidad del producto (mayor a 0)")

class OrderItemCreate(OrderItemBase):
    pass # El front solo manda est, el backend se encarga de calcular el precio
    
class OrderItemInDB(OrderItemBase):
    id: int
    order_id: int
    price: float # Precio congelado al momento de compra
    tax_rate: float
    tax_amount: float
    total: float # quantity * price
    created_at: datetime
    
    class Config:
        from_attributes = True

# -------------------------------------------------------------------
# 2. ESQUEMAS PARA EL PEDIDO (Order)
# -------------------------------------------------------------------

class OrderBase(BaseModel):
    """
    Campos comunes que existen en casi todos los estados de un pedido.
    """
    payment_method: Optional[Literal["stripe", "paypal", "transfer", "pos", "unspecified"]] = Field("unspecified", description="Método de pago")
    shipping_method: Optional[Literal["standard", "express", "pickup", "unspecified"]] = Field("standard", description="Método de envío")
    notes: Optional[str] = Field(None, description="Notas adicionales del cliente")

class OrderCreate(OrderBase):
    """
    Lo que envía el Frontend cuando el cliente le da a "Comprar".
    Precios, num de orden, etc... se calculan en el backend por seguridad.
    """
    items: List[OrderItemCreate] = Field(..., min_items=1, description="Lista de productos a comprar")
    customer_id: int = Field(..., description="ID del cliente que compra")
    shipping_address_id: Optional[int] = Field(None, description="ID de la dirección de envío elegida por el cliente")
    billing_address_id: Optional[int] = Field(None, description="ID de la dirección de facturación elegida por el cliente")
    # Los strings de dirección (shipping_address y billing_address) NO se permiten en el payload aquí; se generan por el Backend.

class OrderUpdate(BaseModel):
    """
    Lo que envia (un Admin por ejemplo) para actualizar un pedido en curso
    """
    status: Optional[OrderStatus] = Field(None, description="Estado del pedido")
    payment_status: Optional[PaymentStatus] = Field(None, description="Estado del pago")
    shipping_address: Optional[str] = None # Admin si puede cambiar texto a pelo en un apuro
    billing_address: Optional[str] = None
    notes: Optional[str] = None
    # No permitimos cambiar los totales ni los items por aquí. Si cambia un item, 
    # se suele requerir cancelar la orden o un endpoint especial para recalcularlo.

class OrderInDBBase(OrderBase):
    """
    Representación exacta de cómo está guardado en la Base de Datos.
    Incluye los campos generados por el sistema.
    """
    id: int
    order_number: str
    customer_id: int
    shipping_address: Optional[str] = None
    shipping_address_id: Optional[int] = None
    billing_address: Optional[str] = None
    billing_address_id: Optional[int] = None
    status: OrderStatus
    payment_status: PaymentStatus
    total_amount: float
    shipping_cost: float
    tax_amount: float
    discount_amount: float
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True # Clave para que Pydantic lea los objetos de SQLAlchemy

class OrderResponse(OrderInDBBase):
    """
    Lo que se devuelve al Frontend cuando pide ver un pedido concreto (GET /orders/1)
    """
    items: List[OrderItemInDB] = []
    # Aquí en el futuro podrías añadir 'payments: List[OrderPaymentResponse]', etc.
