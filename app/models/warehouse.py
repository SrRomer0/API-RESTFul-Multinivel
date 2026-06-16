from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class Warehouse(SoftDeleteMixin, Base):
    __tablename__ = "warehouses"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    company_country_id = Column(Integer, ForeignKey("company_countries.id"), nullable=False)
    country_id = Column(Integer, ForeignKey("country.id"), nullable=False)
    province_id = Column(Integer, ForeignKey("province.id"), nullable=True)
    
    # Información básica
    name = Column(String, nullable=False, index=True)
    code = Column(String, nullable=True, index=True)  # Código interno del almacén
    description = Column(Text, nullable=True)
    
    # Dirección completa
    address = Column(String, nullable=False)
    postal_code = Column(String, nullable=True)
    city = Column(String, nullable=False)
    
    # Información de contacto
    phone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    manager_name = Column(String, nullable=True)  # Responsable del almacén
    
    is_main = Column(Boolean, default=False, nullable=False)  # Almacén principal del país
    
    # Control de fechas
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relaciones
    company = relationship("Company", back_populates="warehouses")
    company_country = relationship("CompanyCountry", back_populates="warehouses")
    country = relationship("Country")
    province = relationship("Province")

    def __repr__(self):
        return f"<Warehouse(id={self.id}, name={self.name}, country_id={self.country_id})>"
