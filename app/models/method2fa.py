from sqlalchemy import Column, Integer, String, Boolean
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class Method2FA(SoftDeleteMixin,Base):
    __tablename__ = "methods_2fa"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)
    description = Column(String, nullable=True)
    enabled = Column(Boolean, default=True, nullable=False)
    field = Column(String, nullable=True)
