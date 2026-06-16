from contextvars import ContextVar
from typing import Optional

# Variable de contexto para almacenar el ID del usuario actual durante la solicitud
current_user_id: ContextVar[Optional[int]] = ContextVar("current_user_id", default=None)
