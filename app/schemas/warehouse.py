from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class WarehouseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    address: str = Field(..., min_length=1, max_length=500)
    city: str = Field(..., min_length=1, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    company_id: Optional[int] = None
    company_country_id: Optional[int] = None
    country_id: int
    province_id: Optional[int] = None
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    manager_name: Optional[str] = Field(None, max_length=255)
    is_active: bool = Field(default=True)
    is_main: bool = Field(default=False, description="Almacén principal para el país")

class WarehouseCreate(WarehouseBase):
    pass

class WarehouseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    address: Optional[str] = Field(None, min_length=1, max_length=500)
    city: Optional[str] = Field(None, min_length=1, max_length=100)
    postal_code: Optional[str] = Field(None, max_length=20)
    company_country_id: Optional[int] = None
    country_id: Optional[int] = None
    province_id: Optional[int] = None
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    manager_name: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None
    is_main: Optional[bool] = None

class WarehouseInDBBase(WarehouseBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class Warehouse(WarehouseInDBBase):
    pass

# Simplified version without forward references for now
class WarehouseWithDetails(WarehouseInDBBase):
    """Warehouse with related entities (simplified)"""
    pass
