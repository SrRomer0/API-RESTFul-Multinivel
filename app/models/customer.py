from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class Customer(SoftDeleteMixin, Base):
    __tablename__ = "customers"

    id = Column(Integer, ForeignKey("users.id"), primary_key=True, index=True)
    sponsor_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    enrollment_date = Column(DateTime, default=datetime.utcnow, nullable=False)
    status = Column(String, default="active", nullable=False)  # active, inactive, suspended

    # Constraint para evitar auto-sponsorship
    __table_args__ = (
        CheckConstraint('id != sponsor_id', name='no_self_sponsor'),
    )

    # Relaciones
    user = relationship("User", back_populates="customer", uselist=False)
    sponsor = relationship("Customer", remote_side=[id], back_populates="downline")
    downline = relationship("Customer", back_populates="sponsor")
    orders = relationship("Order", back_populates="customer")

    def __repr__(self):
        return f"<Customer(id={self.id}, sponsor_id={self.sponsor_id})>"
