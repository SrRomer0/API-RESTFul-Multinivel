from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import SoftDeleteMixin
import enum

class UserRole(str, enum.Enum):
    admin = "admin"
    customer = "customer"

class User(SoftDeleteMixin, Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default=UserRole.customer.value, nullable=False)
    
    # Relación con empresa
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True)
    
    # Relaciones
    company = relationship("Company", back_populates="users")
    customer = relationship("Customer", back_populates="user", uselist=False)
    profile = relationship("UserProfile", back_populates="user", uselist=False)
