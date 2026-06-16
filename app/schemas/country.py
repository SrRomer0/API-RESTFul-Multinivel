from pydantic import BaseModel
from typing import Optional

class CountryBase(BaseModel):
    name: str
    state: Optional[int] = None
    code: Optional[str] = None
    language_code: Optional[str] = None
    phone_code: Optional[str] = None
    iva1: Optional[float] = None
    iva2: Optional[float] = None
    iva3: Optional[float] = None
    irpf: Optional[float] = None
    iva_commissions: Optional[float] = None
    abbreviation_irpf: Optional[str] = None
    abbreviation_iva: Optional[str] = None
    language_message: Optional[str] = None
    zone: Optional[str] = None

class CountryCreate(CountryBase):
    pass

class CountryUpdate(CountryBase):
    pass

class CountryOut(CountryBase):
    id: int
    class Config:
        from_attributes = True

# Alias para compatibilidad
Country = CountryOut
