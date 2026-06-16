from pydantic import BaseModel, Field, validator, model_validator
from typing import Optional, List
from datetime import datetime
import re

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="Nombre de la categoría")
    description: Optional[str] = Field(None, description="Descripción de la categoría")
    slug: str = Field(..., min_length=1, max_length=255, description="Slug para URL amigable")
    parent_category_id: Optional[int] = Field(None, description="ID de la categoría padre")
    is_active: bool = Field(default=True, description="Si la categoría está activa")
    is_visible: bool = Field(default=True, description="Si la categoría es visible al público")
    sort_order: int = Field(default=0, description="Orden de visualización")
    icon: Optional[str] = Field(None, max_length=100, description="Icono de la categoría")
    color: Optional[str] = Field(None, max_length=7, description="Color hexadecimal")
    image_url: Optional[str] = Field(None, max_length=500, description="URL de imagen principal")
    banner_image: Optional[str] = Field(None, max_length=500, description="URL de imagen banner")
    commission_rate: float = Field(default=0.0, ge=0, le=100, description="Porcentaje de comisión")
    tax_category: str = Field(default="standard", max_length=50, description="Categoría fiscal")
    return_policy_days: int = Field(default=30, ge=0, le=365, description="Días de política de devolución")

    # Valida un nombre de categoría (by Diego)
    @validator('name', pre=True)
    def validate_name(cls, v):
        if not v.strip(): # No puede estar vacío
            raise ValueError('El nombre no puede estar vacío')
        return v.strip()


    @validator('slug')
    def validate_slug(cls, v):
        if not re.match(r'^[a-z0-9-]+$', v):
            raise ValueError('El slug solo puede contener letras minúsculas, números y guiones')
        return v

    @validator('color')
    def validate_color(cls, v):
        if v and not re.match(r'^#[0-9A-Fa-f]{6}$', v):
            raise ValueError('El color debe ser un código hexadecimal válido (ej: #FF0000)')
        return v

    @validator('tax_category')
    def validate_tax_category(cls, v):
        allowed_categories = ['standard', 'reduced', 'exempt', 'super_reduced']
        if v not in allowed_categories:
            raise ValueError(f'Categoría fiscal debe ser una de: {", ".join(allowed_categories)}')
        return v

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    slug: Optional[str] = Field(None, min_length=1, max_length=255)
    parent_category_id: Optional[int] = None
    is_active: Optional[bool] = None
    is_visible: Optional[bool] = None
    sort_order: Optional[int] = None
    icon: Optional[str] = Field(None, max_length=100)
    color: Optional[str] = Field(None, max_length=7)
    image_url: Optional[str] = Field(None, max_length=500)
    banner_image: Optional[str] = Field(None, max_length=500)
    commission_rate: Optional[float] = Field(None, ge=0, le=100)
    tax_category: Optional[str] = Field(None, max_length=50)
    return_policy_days: Optional[int] = Field(None, ge=0, le=365)

    # Valida un nombre de categoría (by Diego)
    @validator('name', pre=True)
    def validate_name(cls, v):
        if not v.strip(): # No puede estar vacío
            raise ValueError('El nombre no puede estar vacío')
        return v.strip()


    @validator('slug')
    def validate_slug(cls, v):
        if v and not re.match(r'^[a-z0-9-]+$', v):
            raise ValueError('El slug solo puede contener letras minúsculas, números y guiones')
        return v

    @validator('color')
    def validate_color(cls, v):
        if v and not re.match(r'^#[0-9A-Fa-f]{6}$', v):
            raise ValueError('El color debe ser un código hexadecimal válido (ej: #FF0000)')
        return v

    @validator('tax_category')
    def validate_tax_category(cls, v):
        if v:
            allowed_categories = ['standard', 'reduced', 'exempt', 'super_reduced']
            if v not in allowed_categories:
                raise ValueError(f'Categoría fiscal debe ser una de: {", ".join(allowed_categories)}')
        return v

class CategoryInDBBase(CategoryBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    full_path: Optional[str] = None
    level: Optional[int] = None
    parent_name: Optional[str] = None

    class Config:
        from_attributes = True

class Category(CategoryInDBBase):
    pass

class CategoryWithChildren(CategoryInDBBase):
    """Categoría con sus hijos (sin referencia al padre)"""
    children: List['CategoryWithChildren'] = []
    
    class Config:
        from_attributes = True

class CategoryWithParent(CategoryInDBBase):
    """Categoría con información del padre"""
    parent: Optional['CategoryWithParent'] = None
    
    class Config:
        from_attributes = True

class CategoryTree(CategoryInDBBase):
    """Categoría con estructura completa de árbol"""
    children: List['CategoryTree'] = []
    
    class Config:
        from_attributes = True

# Para resolver referencias circulares
CategoryWithChildren.model_rebuild()
CategoryWithParent.model_rebuild()
CategoryTree.model_rebuild()
