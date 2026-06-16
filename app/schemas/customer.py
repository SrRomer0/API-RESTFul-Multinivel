from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List

# --- Schemas para User (reducido para este contexto) ---
class UserForDownline(BaseModel):
    id: int
    username: str
    email: str

    class Config:
        from_attributes = True

class CustomerBase(BaseModel):
    sponsor_id: Optional[int] = None
    status: str = "active"

class CustomerCreate(CustomerBase):
    id: int  # Ahora es el user_id que se convierte en id

class CustomerUpdate(BaseModel):
    status: Optional[str] = None

class CustomerOut(CustomerBase):
    id: int  # Es el mismo que user_id
    enrollment_date: datetime
    is_active: bool
    deleted_at: Optional[datetime] = None
    deleted_by: Optional[int] = None

    class Config:
        from_attributes = True

# --- Schemas combinados para respuestas enriquecidas ---
class CustomerWithUserOut(CustomerOut):
    user: Optional[UserForDownline] = None

# --- Schemas para la jerarquía ---
class CustomerHierarchyNode(CustomerWithUserOut):
    children: List['CustomerHierarchyNode'] = []

class CustomerHierarchy(BaseModel):
    children: List[CustomerHierarchyNode]

# Reconstruir el modelo para resolver las referencias forward
CustomerHierarchyNode.model_rebuild()

class CustomerWithDownline(CustomerOut):
    downline_count: int
    downline: Optional[List[CustomerWithUserOut]] = None

    class Config:
        from_attributes = True
