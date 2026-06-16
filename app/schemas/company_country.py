from pydantic import BaseModel, Field
from typing import Optional, Union
from datetime import datetime

# Esquemas simplificados para evitar referencias circulares
class CompanyInCompanyCountry(BaseModel):
    id: int
    name: str
    legal_name: Optional[str] = None
    
    class Config:
        from_attributes = True

class CountryInCompanyCountry(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    
    class Config:
        from_attributes = True

class CompanyCountryBase(BaseModel):
    company_id: int
    country_id: int
    billing_prefix: str = Field(..., min_length=1, max_length=10, description="Prefijo para numeración de facturas")
    is_active: bool = Field(default=True)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class CompanyCountryCreate(CompanyCountryBase):
    pass

class CompanyCountryUpdate(BaseModel):
    billing_prefix: Optional[str] = Field(None, min_length=1, max_length=10)
    is_active: Optional[bool] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class CompanyCountryInDBBase(CompanyCountryBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class CompanyCountry(CompanyCountryInDBBase):
    pass

class CompanyCountryWithDetails(CompanyCountryInDBBase):
    """CompanyCountry with related entities"""
    company: Optional[CompanyInCompanyCountry] = None
    country: Optional[CountryInCompanyCountry] = None
    
    class Config:
        from_attributes = True
