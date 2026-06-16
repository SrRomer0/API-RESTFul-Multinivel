from pydantic import BaseModel, Field, AliasChoices
from typing import Optional
from enum import Enum

class AddressType(str, Enum):
    billing = "billing"
    shipping = "shipping"
    primary = "primary"

class UserAddressBase(BaseModel):
    address: str
    city: Optional[str] = None
    province_id: Optional[int] = None
    country_id: Optional[int] = None
    postal_code: Optional[str] = None
    type_address: Optional[AddressType] = None  # billing/shipping/primary

class UserAddressCreate(UserAddressBase):
    pass

class UserAddressUpdate(BaseModel):
    address: Optional[str] = None
    city: Optional[str] = None
    province_id: Optional[int] = None
    country_id: Optional[int] = None
    postal_code: Optional[str] = None
    type_address: Optional[AddressType] = None

class UserAddressOut(UserAddressBase):
    id: int
    user_id: int
    class Config:
        from_attributes = True
