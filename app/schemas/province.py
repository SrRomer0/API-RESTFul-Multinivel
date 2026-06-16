from pydantic import BaseModel
from typing import Optional

class ProvinceBase(BaseModel):
    name: str
    state: Optional[int] = None
    iva1: Optional[float] = None
    iva2: Optional[float] = None
    iva3: Optional[float] = None
    irpf: Optional[float] = None
    iva_commissions: Optional[float] = None
    abbreviation_iva: Optional[str] = None
    abbreviation_irpf: Optional[str] = None
    country_id: int

class ProvinceCreate(ProvinceBase):
    pass

class ProvinceUpdate(BaseModel):
    name: Optional[str] = None
    state: Optional[int] = None
    iva1: Optional[float] = None
    iva2: Optional[float] = None
    iva3: Optional[float] = None
    irpf: Optional[float] = None
    iva_commissions: Optional[float] = None
    abbreviation_iva: Optional[str] = None
    abbreviation_irpf: Optional[str] = None
    country_id: Optional[int] = None

class ProvinceOut(ProvinceBase):
    id: int
    country_name: Optional[str] = None
    
    class Config:
        from_attributes = True

# Alias para compatibilidad
Province = ProvinceOut
