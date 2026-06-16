from datetime import timezone, datetime

def convert_datetime_to_naive(v):
    """Convertir datetime aware a naive en UTC para SQLAlchemy"""
    if v and v.tzinfo:
        return v.astimezone(timezone.utc).replace(tzinfo=None)
    return v