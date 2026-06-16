from sqlalchemy import Column, Integer, String, ForeignKey, Enum
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import SoftDeleteMixin
import enum

class AddressType(enum.Enum):
    billing = "billing"
    shipping = "shipping"
    primary = "primary"

class UserAddress(SoftDeleteMixin, Base):
    __tablename__ = "user_address"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    address = Column(String, nullable=False)
    city = Column(String, nullable=True)
    province_id = Column(Integer, ForeignKey("province.id"), nullable=True)
    country_id = Column(Integer, ForeignKey("country.id"), nullable=True)
    postal_code = Column(String, nullable=True)
    type_address = Column(Enum(AddressType), nullable=True)

    user = relationship("User", backref="addresses")
    province = relationship("Province")
    country = relationship("Country")
