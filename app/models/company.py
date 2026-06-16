from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class Company(SoftDeleteMixin, Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    legal_name = Column(String, nullable=True)  # Nombre legal/fiscal
    description = Column(Text, nullable=True)
    tax_id = Column(String, nullable=True)  # NIF/CIF/Tax ID
    website = Column(String, nullable=True)
    email = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relaciones
    company_countries = relationship("CompanyCountry", back_populates="company")
    warehouses = relationship("Warehouse", back_populates="company")
    users = relationship("User", back_populates="company")

    def __repr__(self):
        return f"<Company(id={self.id}, name={self.name})>"
