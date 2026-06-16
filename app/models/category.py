from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, CheckConstraint, Index
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base
from app.models.base import SoftDeleteMixin

class Category(SoftDeleteMixin, Base):
    __tablename__ = "categories"
    __table_args__ = (
        CheckConstraint("parent_category_id != id", name="ck_category_parent_not_self"),
        Index("ix_categories_parent_category_id", "parent_category_id"),
    )

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    slug = Column(String(255), unique=True, nullable=False, index=True)
    
    # Jerarquía - categoría padre
    parent_category_id = Column(Integer, ForeignKey("categories.id"), nullable=True, index=True)

    # Visualización y orden (is_active viene de SoftDeleteMixin)
    is_visible = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)

    # Elementos visuales
    icon = Column(String(100), nullable=True)  # Nombre del icono o clase CSS
    color = Column(String(7), nullable=True)   # Color hexadecimal #FF0000
    image_url = Column(String(500), nullable=True)  # URL de imagen principal
    banner_image = Column(String(500), nullable=True)  # URL de banner
    
    # Configuración de negocio
    commission_rate = Column(Float, default=0.0, nullable=False)  # Porcentaje de comisión (ej: 5.5 = 5.5%)
    tax_category = Column(String(50), default="standard", nullable=False)  # Categoría fiscal
    return_policy_days = Column(Integer, default=30, nullable=False)  # Días de política de devolución
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    # Relaciones
    parent = relationship("Category", remote_side=[id], back_populates="children")
    children = relationship("Category", back_populates="parent", cascade="all, delete-orphan")
    products = relationship("Product", secondary="product_categories", back_populates="categories")

    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}', parent_id={self.parent_category_id})>"
    
    @property
    def full_path(self):
        """Obtiene la ruta completa de la categoría: Padre > Hijo > Nieto"""
        path = []
        current = self
        while current:
            path.insert(0, current.name)
            current = current.parent
        return " > ".join(path)
    
    @property
    def level(self):
        """Calcula el nivel de profundidad de la categoría (0 = raíz)"""
        level = 0
        current = self.parent
        while current:
            level += 1
            current = current.parent
        return level
    
    def get_all_children(self):
        """Obtiene todos los hijos recursivamente"""
        children = []
        for child in self.children:
            children.append(child)
            children.extend(child.get_all_children())
        return children
    
    def is_descendant_of(self, potential_ancestor):
        """Verifica si esta categoría es descendiente de otra"""
        current = self.parent
        while current:
            if current.id == potential_ancestor.id:
                return True
            current = current.parent
        return False
