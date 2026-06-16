from sqlalchemy import Column, Integer, DateTime, Boolean, event
from sqlalchemy.orm import Session
from datetime import datetime

class SoftDeleteMixin:
    is_active = Column(Boolean, default=True, nullable=False)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(Integer, nullable=True)

    def soft_delete(self, user_id: int = None):
        self.is_active = False
        self.deleted_at = datetime.utcnow()
        self.deleted_by = user_id

    # Para los modelos que tienen campos adicionales de estado
        # Provinces
        if hasattr(self, 'state'):
            self.state = 0

        # Orders
        if hasattr(self, 'status'):
            self.status = "cancelled"

        # Warehouses
        if hasattr(self, 'is_main'):
            self.is_main = False
        
        # Method2FA
        if hasattr(self, 'enabled'):
            self.enabled = False

# --- ESTO ES LO "ÓPTIMO" ---
from app.core.context import current_user_id

# Escuchamos antes de que SQLAlchemy intente borrar algo
@event.listens_for(Session, "before_flush")
def handle_soft_delete(session, flush_context, instances):
    # Obtenemos el ID del usuario del contexto global de la petición
    user_id = current_user_id.get()
    
    for obj in session.deleted:
        if isinstance(obj, SoftDeleteMixin):
            # 1. Cancelamos el borrado físico moviéndolo de nuevo a la sesión
            session.add(obj)
            # 2. Ejecutamos el soft delete literal con el ID del usuario
            obj.soft_delete(user_id=user_id)
