from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class UserTOTP(SoftDeleteMixin, Base):
    __tablename__ = "user_totp"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    method2fa_id = Column(Integer, ForeignKey("methods_2fa.id"), nullable=False)
    secret = Column(String, nullable=False)
    confirmed = Column(Boolean, default=False, nullable=False)

    user = relationship("User", backref="totps")
    method2fa = relationship("Method2FA", backref="user_totps")
