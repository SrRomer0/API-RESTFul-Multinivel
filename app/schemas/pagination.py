from typing import TypeVar, Generic, List, Optional, Dict, Any
from pydantic import BaseModel

T = TypeVar('T')

class FilterParam(BaseModel):
    field: str
    value: Any
    operator: str = "ilike"  # ilike, eq, gt, lt, gte, lte, in

class PaginationParams(BaseModel):
    page: int = 1
    page_size: int = 10
    size: Optional[int] = None  # Alias para page_size
    filters: Optional[List[FilterParam]] = []
    search: Optional[str] = None  # Búsqueda general
    search_fields: Optional[List[str]] = []  # Campos donde buscar
    order_by: Optional[str] = None  # Campo para ordenar
    order_dir: Optional[str] = "asc"  # Dirección del ordenamiento (asc/desc)
    
    def __init__(self, **data):
        # Si se proporciona 'size', usarlo como 'page_size'
        if 'size' in data and data['size'] is not None:
            data['page_size'] = data['size']
        super().__init__(**data)
    
    def get_offset(self) -> int:
        return (self.page - 1) * self.page_size
    
    def get_limit(self) -> int:
        return self.page_size

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    count: int  # Alias para total (para compatibilidad con frontend)
    page: int
    page_size: int
    total_pages: int
    has_next: bool
    has_previous: bool
    
    @classmethod
    def create(cls, items: List[T], total: int, page: int, page_size: int):
        total_pages = (total + page_size - 1) // page_size
        return cls(
            items=items,
            total=total,
            count=total,  # Asignar el mismo valor a count
            page=page,
            page_size=page_size,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_previous=page > 1
        )
