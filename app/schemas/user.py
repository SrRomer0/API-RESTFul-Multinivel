from pydantic import BaseModel, EmailStr
from enum import Enum
from typing import Optional, List
from app.schemas.user_profile import UserProfileOut, UserProfileUpdate
from app.schemas.user_address import UserAddressOut, UserAddressUpdate, UserAddressCreate

class UserRole(str, Enum):
    admin = "admin"
    customer = "customer"

class UserBase(BaseModel):
    username: str
    email: str

class UserCreate(UserBase):
    password: str
    company_id: Optional[int] = None
    role: Optional[UserRole] = None
    name: Optional[str] = None
    address: Optional[UserAddressCreate] = None

class CustomerRegister(UserBase):
    password: str
    sponsor_id: Optional[int] = None
    name: Optional[str] = None
    address: Optional[UserAddressCreate] = None

class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None
    sponsor_id: Optional[int] = None
    profile: Optional[UserProfileUpdate] = None
    addresses: Optional[List[UserAddressUpdate]] = None

class UserOut(UserBase):
    id: int
    role: UserRole
    is_active: bool
    sponsor_username: Optional[str] = None
    sponsor_id: Optional[int] = None
    profile: Optional[UserProfileOut] = None
    addresses: List[UserAddressOut] = []
    name: Optional[str] = ""

    class Config:
        from_attributes = True

class UserTOTPCreate(BaseModel):
    method2fa_id: int

class UserTOTPOut(BaseModel):
    id: int
    user_id: int
    method2fa_id: int
    confirmed: bool
    # No exponer el secreto en la respuesta

    class Config:
        from_attributes = True
