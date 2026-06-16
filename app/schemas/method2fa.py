from pydantic import BaseModel
from typing import Optional

class Method2FABase(BaseModel):
    name: str
    description: Optional[str] = None
    enabled: bool = True
    field: Optional[str] = None

class Method2FACreate(Method2FABase):
    pass

class Method2FAUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    enabled: Optional[bool] = None
    field: Optional[str] = None

class Method2FAOut(Method2FABase):
    id: int
    is_active: Optional[int] = None
    deleted_at: Optional[str] = None
    deleted_by: Optional[str] = None

    class Config:
        from_attributes = True
