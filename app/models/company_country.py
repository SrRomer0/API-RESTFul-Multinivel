from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class CompanyCountry(SoftDeleteMixin, Base):
    __tablename__ = "company_countries"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    country_id = Column(Integer, ForeignKey("country.id"), nullable=False)
    
    # Configuración de facturación
    billing_prefix = Column(String, nullable=False)  # "ES", "CO", etc.
    
    # Configuración operativa
    start_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    end_date = Column(DateTime, nullable=True)  # Para cerrar operaciones en un país
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relaciones
    company = relationship("Company", back_populates="company_countries")
    country = relationship("Country")
    warehouses = relationship("Warehouse", back_populates="company_country")

    def __repr__(self):
        return f"<CompanyCountry(id={self.id}, company_id={self.company_id}, country_id={self.country_id}, billing_prefix={self.billing_prefix})>"
    
    def get_next_invoice_number(self, year: int = None):
        """
        Método para calcular el siguiente número de factura para este país/año
        Se implementará cuando tengamos el modelo de facturas
        """
        if year is None:
            year = datetime.now().year
        # TODO: Implementar cuando tengamos el modelo Invoice
        # return max(invoices.filter(year=year)) + 1
        return 1
