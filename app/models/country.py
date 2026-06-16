from sqlalchemy import Column, Integer, String, Float
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class Country(SoftDeleteMixin, Base):
    __tablename__ = "country"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    state = Column(Integer, nullable=True, default=1)
    code = Column(String, nullable=True)
    language_code = Column(String, nullable=True)
    phone_code = Column(String, nullable=True)
    iva1 = Column(Float, nullable=True)
    iva2 = Column(Float, nullable=True)
    iva3 = Column(Float, nullable=True)
    irpf = Column(Float, nullable=True)
    iva_commissions = Column(Float, nullable=True)
    abbreviation_irpf = Column(String, nullable=True)
    abbreviation_iva = Column(String, nullable=True)
    language_message = Column(String, nullable=True)
    
    # Relación con Provinces
    provinces = relationship("Province", back_populates="country")
    zone = Column(String, nullable=True)
