from sqlalchemy import or_, and_, asc, desc
from sqlalchemy.sql import Select
from app.schemas.pagination import FilterParam, PaginationParams
from typing import Dict, Any

def apply_filters(query: Select, model_class, pagination: PaginationParams, related_models: Dict[str, Any] = None) -> Select:
    """
    Aplica filtros dinámicos a una consulta SQLAlchemy, incluyendo campos relacionados
    
    Args:
        query: Query SQLAlchemy
        model_class: Clase del modelo principal
        pagination: Parámetros de paginación con filtros
        related_models: Diccionario con modelos relacionados y sus aliases
                       Ej: {"country": Country, "country_name": Country.name}
    """
    if not pagination.filters:
        return query
    
    conditions = []
    
    for filter_param in pagination.filters:
        field_name = filter_param.field
        value = filter_param.value
        operator = filter_param.operator
        
        field = None
        
        # Primero, intentar buscar en el modelo principal
        if hasattr(model_class, field_name):
            field = getattr(model_class, field_name)
        
        # Si no se encuentra, buscar en modelos relacionados
        elif related_models and field_name in related_models:
            field = related_models[field_name]
        
        # Si no se encuentra el campo, continuar con el siguiente filtro
        if field is None:
            continue
        
        # Aplicar operadores
        if operator == "eq":
            conditions.append(field == value)
        elif operator == "ilike":
            conditions.append(field.ilike(f"%{value}%"))
        elif operator == "like":
            conditions.append(field.like(f"%{value}%"))
        elif operator == "gt":
            conditions.append(field > value)
        elif operator == "lt":
            conditions.append(field < value)
        elif operator == "gte":
            conditions.append(field >= value)
        elif operator == "lte":
            conditions.append(field <= value)
        elif operator == "in":
            if isinstance(value, list):
                conditions.append(field.in_(value))
        elif operator == "not_eq":
            conditions.append(field != value)
    
    # Aplicar todas las condiciones con AND
    if conditions:
        query = query.where(and_(*conditions))
    
    return query

def apply_search(query: Select, model_class, pagination: PaginationParams, related_models: Dict[str, Any] = None) -> Select:
    """
    Aplica búsqueda general en múltiples campos, incluyendo campos relacionados
    """
    if not pagination.search or not pagination.search_fields:
        return query
    
    search_conditions = []
    search_term = pagination.search
    
    for field_name in pagination.search_fields:
        field = None
        
        # Buscar en el modelo principal
        if hasattr(model_class, field_name):
            field = getattr(model_class, field_name)
        
        # Buscar en modelos relacionados
        elif related_models and field_name in related_models:
            field = related_models[field_name]
        
        if field is not None:
            # Solo aplicar búsqueda de texto en campos string
            try:
                if hasattr(field.type, 'python_type') and field.type.python_type == str:
                    search_conditions.append(field.ilike(f"%{search_term}%"))
            except:
                # Para campos relacionados que pueden no tener type directamente
                search_conditions.append(field.ilike(f"%{search_term}%"))
    
    # Aplicar búsqueda con OR (buscar en cualquiera de los campos)
    if search_conditions:
        query = query.where(or_(*search_conditions))
    
    return query

def apply_ordering(query: Select, model_class, pagination: PaginationParams, related_models: Dict[str, Any] = None) -> Select:
    """
    Aplica ordenamiento a la consulta, incluyendo campos relacionados
    """
    if not pagination.order_by:
        return query
    
    field = None
    
    # Buscar en el modelo principal
    if hasattr(model_class, pagination.order_by):
        field = getattr(model_class, pagination.order_by)
    
    # Buscar en modelos relacionados
    elif related_models and pagination.order_by in related_models:
        field = related_models[pagination.order_by]
    
    if field is None:
        return query
    
    if pagination.order_dir and pagination.order_dir.lower() == "desc":
        query = query.order_by(desc(field))
    else:
        query = query.order_by(asc(field))
    
    return query
