from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import SoftDeleteMixin


class Province(SoftDeleteMixin, Base): # Remove SoftDeleteMixin
    __tablename__ = "province"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    state = Column(Integer, nullable=True)
    iva1 = Column(Float, nullable=True)
    iva2 = Column(Float, nullable=True)
    iva3 = Column(Float, nullable=True)
    irpf = Column(Float, nullable=True)
    iva_commissions = Column(Float, nullable=True)
    abbreviation_iva = Column(String, nullable=True)
    abbreviation_irpf = Column(String, nullable=True)
    country_id = Column(Integer, ForeignKey('country.id'), nullable=False)
    
    # Relación con Country
    country = relationship("Country", back_populates="provinces")
