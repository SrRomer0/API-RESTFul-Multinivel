from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy import and_, desc, select, func, or_, case
from sqlalchemy.orm import aliased
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryWithParent
from app.schemas.pagination import PaginationParams, FilterParam

async def get_category(db: AsyncSession, category_id: int) -> Optional[Category]:
    """Obtener una categoría por ID con relaciones cargadas"""
    parent_alias = aliased(Category)
    
    result = await db.execute(
        select(Category, parent_alias.name.label('parent_name'))
        .outerjoin(parent_alias, Category.parent_category_id == parent_alias.id)
        .options(
            selectinload(Category.parent),
            selectinload(Category.children)
        )
        .filter(Category.id == category_id)
    )
    row = result.first()
    if row:
        category = row[0]
        parent_name = row[1]
        category.parent_name = parent_name
        return category
    return None

async def get_category_by_slug(db: AsyncSession, slug: str) -> Optional[Category]:
    """Obtener una categoría por slug"""
    parent_alias = aliased(Category)
    
    result = await db.execute(
        select(Category, parent_alias.name.label('parent_name'))
        .outerjoin(parent_alias, Category.parent_category_id == parent_alias.id)
        .options(
            selectinload(Category.parent),
            selectinload(Category.children)
        )
        .filter(Category.slug == slug)
    )
    row = result.first()
    if row:
        category = row[0]
        parent_name = row[1]
        category.parent_name = parent_name
        return category
    return None

async def get_categories(
    db: AsyncSession,
    parent_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    is_visible: Optional[bool] = None,
    search: Optional[str] = None,
    tax_category: Optional[str] = None,
    min_commission_rate: Optional[float] = None,
    max_commission_rate: Optional[float] = None,
    order_by: str = "sort_order",
    sort_direction: str = "asc",
    skip: int = 0,
    limit: int = 100
) -> List[Category]:
    """Obtener lista de categorías con filtros y ordenamiento"""
    # Crear alias para la tabla padre
    parent_alias = aliased(Category)
    
    query = select(Category, parent_alias.name.label('parent_name')).outerjoin(
        parent_alias, Category.parent_category_id == parent_alias.id
    ).options(
        selectinload(Category.parent),
        selectinload(Category.children)
    )
    
    # Filtros
    if parent_id is not None:
        query = query.filter(Category.parent_category_id == parent_id)
    
    if is_active is not None:
        query = query.filter(Category.is_active == is_active)
    
    if is_visible is not None:
        query = query.filter(Category.is_visible == is_visible)
    
    if tax_category:
        query = query.filter(Category.tax_category == tax_category)
    
    if min_commission_rate is not None:
        query = query.filter(Category.commission_rate >= min_commission_rate)
    
    if max_commission_rate is not None:
        query = query.filter(Category.commission_rate <= max_commission_rate)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Category.name.ilike(search_term),
                Category.description.ilike(search_term),
                Category.slug.ilike(search_term)
            )
        )
    
    # Ordenamiento dinámico
    valid_order_fields = {
        "id": Category.id,
        "name": Category.name,
        "slug": Category.slug,
        "sort_order": Category.sort_order,
        "created_at": Category.created_at,
        "commission_rate": Category.commission_rate,
        "return_policy_days": Category.return_policy_days
    }
    
    order_field = valid_order_fields.get(order_by, Category.sort_order)
    
    if sort_direction.lower() == "desc":
        query = query.order_by(order_field.desc(), Category.name.asc())
    else:
        query = query.order_by(order_field.asc(), Category.name.asc())
    
    # Paginación
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    rows = result.all()
    
    # Procesar resultados para agregar parent_name y devolver como diccionario
    categories = []
    for row in rows:
        category = row[0]  # El objeto Category
        parent_name = row[1]  # El parent_name
        # Convertir a diccionario manteniendo is_active como integer
        category_dict = {
            "id": category.id,
            "name": category.name,
            "slug": category.slug,
            "description": category.description,
            "parent_category_id": category.parent_category_id,
            "parent_name": parent_name,
            "is_active": category.is_active,  # Mantener como integer (1/0)
            "is_visible": category.is_visible,
            "sort_order": category.sort_order,
            "icon": category.icon,
            "color": category.color,
            "image_url": category.image_url,
            "banner_image": category.banner_image,
            "commission_rate": category.commission_rate,
            "tax_category": category.tax_category,
            "return_policy_days": category.return_policy_days,
            "created_at": category.created_at,
        }
        categories.append(category_dict)
    
    return categories

async def get_categories_count(
    db: AsyncSession,
    parent_id: Optional[int] = None,
    is_active: Optional[bool] = None,
    is_visible: Optional[bool] = None,
    search: Optional[str] = None,
    tax_category: Optional[str] = None,
    min_commission_rate: Optional[float] = None,
    max_commission_rate: Optional[float] = None
) -> int:
    """Obtener conteo de categorías con filtros"""
    query = select(func.count(Category.id))
    
    # Aplicar los mismos filtros que en get_categories
    if parent_id is not None:
        query = query.filter(Category.parent_category_id == parent_id)
    
    if is_active is not None:
        query = query.filter(Category.is_active == is_active)
    
    if is_visible is not None:
        query = query.filter(Category.is_visible == is_visible)
    
    if tax_category:
        query = query.filter(Category.tax_category == tax_category)
    
    if min_commission_rate is not None:
        query = query.filter(Category.commission_rate >= min_commission_rate)
    
    if max_commission_rate is not None:
        query = query.filter(Category.commission_rate <= max_commission_rate)
    
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Category.name.ilike(search_term),
                Category.description.ilike(search_term),
                Category.slug.ilike(search_term)
            )
        )
    
    result = await db.execute(query)
    return result.scalar()

async def get_root_categories(
    db: AsyncSession,
    is_active: Optional[bool] = True,
    is_visible: Optional[bool] = True,
    order_by: str = "sort_order",
    sort_direction: str = "asc"
) -> List[Category]:
    """Obtener categorías raíz (sin padre) con ordenamiento"""
    query = select(Category).options(
        selectinload(Category.children)
    ).filter(Category.parent_category_id.is_(None))
    
    if is_active is not None:
        query = query.filter(Category.is_active == is_active)
    
    if is_visible is not None:
        query = query.filter(Category.is_visible == is_visible)
    
    # Ordenamiento dinámico
    valid_order_fields = {
        "id": Category.id,
        "name": Category.name,
        "slug": Category.slug,
        "sort_order": Category.sort_order,
        "created_at": Category.created_at,
        "commission_rate": Category.commission_rate,
        "return_policy_days": Category.return_policy_days
    }
    
    order_field = valid_order_fields.get(order_by, Category.sort_order)
    
    if sort_direction.lower() == "desc":
        query = query.order_by(order_field.desc(), Category.name.asc())
    else:
        query = query.order_by(order_field.asc(), Category.name.asc())
    
    result = await db.execute(query)
    return result.scalars().all()

async def get_category_tree(db: AsyncSession, is_active: Optional[bool] = True) -> List[Category]:
    """Obtener el árbol completo de categorías"""
    # Primero obtenemos todas las categorías
    query = select(Category).options(
        selectinload(Category.parent),
        selectinload(Category.children)
    )
    
    if is_active is not None:
        query = query.filter(Category.is_active == is_active)
    
    query = query.order_by(Category.sort_order.asc(), Category.name.asc())
    
    result = await db.execute(query)
    all_categories = result.scalars().all()
    
    # Construir el árbol (solo categorías raíz, los hijos ya están cargados por las relaciones)
    root_categories = [cat for cat in all_categories if cat.parent_category_id is None]
    return root_categories

async def create_category(db: AsyncSession, category: CategoryCreate) -> dict:
    """Crear una nueva categoría"""
    # Verificar que el slug no existe
    existing = await get_category_by_slug(db, category.slug)
    if existing:
        raise ValueError("Ya existe una categoría con este slug")
    
    # Si tiene padre, verificar que existe y evitar ciclos
    if category.parent_category_id:
        parent = await get_category(db, category.parent_category_id)
        if not parent:
            raise ValueError("La categoría padre especificada no existe")
    
    # Convertir Pydantic model a dict
    category_data = category.dict()
    
    db_category = Category(**category_data)
    db.add(db_category)
    await db.commit()
    
    # Recargar con relaciones y devolver como diccionario
    parent_alias = aliased(Category)
    result = await db.execute(
        select(Category, parent_alias.name.label('parent_name'))
        .outerjoin(parent_alias, Category.parent_category_id == parent_alias.id)
        .filter(Category.id == db_category.id)
    )
    row = result.first()
    if row:
        category_obj = row[0]
        parent_name = row[1]
        return {
            "id": category_obj.id,
            "name": category_obj.name,
            "slug": category_obj.slug,
            "description": category_obj.description,
            "parent_category_id": category_obj.parent_category_id,
            "parent_name": parent_name,
            "is_active": category_obj.is_active,  # Mantener como integer (1/0)
            "is_visible": category_obj.is_visible,
            "sort_order": category_obj.sort_order,
            "icon": category_obj.icon,
            "color": category_obj.color,
            "image_url": category_obj.image_url,
            "banner_image": category_obj.banner_image,
            "commission_rate": category_obj.commission_rate,
            "tax_category": category_obj.tax_category,
            "return_policy_days": category_obj.return_policy_days,
            "created_at": category_obj.created_at,
        }
    return None

async def update_category(
    db: AsyncSession,
    category_id: int,
    category: CategoryUpdate
) -> Optional[dict]:
    """Actualizar una categoría existente"""
    db_category = await get_category(db, category_id)
    if not db_category:
        return None
    
    update_data = category.dict(exclude_unset=True)
    
    # Verificar slug único si se está actualizando
    if "slug" in update_data:
        existing = await get_category_by_slug(db, update_data["slug"])
        if existing and existing.id != category_id:
            raise ValueError("Ya existe una categoría con este slug")
    
    # Verificar padre válido y evitar ciclos
    if "parent_category_id" in update_data and update_data["parent_category_id"]:
        parent = await get_category(db, update_data["parent_category_id"])
        if not parent:
            raise ValueError("La categoría padre especificada no existe")
        
        # Verificar que no se cree un ciclo
        if parent.is_descendant_of(db_category) or parent.id == category_id:
            raise ValueError("No se puede asignar una categoría como padre de sí misma o de sus ancestros")

    # Aplicar cambios
    for field, value in update_data.items():
        setattr(db_category, field, value)
    
    await db.commit()
    
    # Recargar con relaciones y devolver como diccionario
    parent_alias = aliased(Category)
    result = await db.execute(
        select(Category, parent_alias.name.label('parent_name'))
        .outerjoin(parent_alias, Category.parent_category_id == parent_alias.id)
        .filter(Category.id == category_id)
    )
    row = result.first()
    if row:
        category_obj = row[0]
        parent_name = row[1]
        return {
            "id": category_obj.id,
            "name": category_obj.name,
            "slug": category_obj.slug,
            "description": category_obj.description,
            "parent_category_id": category_obj.parent_category_id,
            "parent_name": parent_name,
            "is_active": category_obj.is_active,  # Mantener como integer (1/0)
            "is_visible": category_obj.is_visible,
            "sort_order": category_obj.sort_order,
            "icon": category_obj.icon,
            "color": category_obj.color,
            "image_url": category_obj.image_url,
            "banner_image": category_obj.banner_image,
            "commission_rate": category_obj.commission_rate,
            "tax_category": category_obj.tax_category,
            "return_policy_days": category_obj.return_policy_days,
            "created_at": category_obj.created_at,
        }
    return None

async def delete_category(db: AsyncSession, category_id: int) -> bool:
    """Eliminar una categoría (soft delete)"""
    db_category = await get_category(db, category_id)
    if not db_category:
        return False
    
    # Verificar que no tenga hijos activos
    active_children = [child for child in db_category.children if child.is_active == True]
    if active_children:
        raise ValueError("No se puede eliminar una categoría que tiene categorías hijas activas")
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_category)
    await db.commit()
    return True

async def get_categories_by_parent(
    db: AsyncSession,
    parent_id: Optional[int],
    is_active: bool = True
) -> List[dict]:
    """Obtener todas las categorías de un padre específico"""
    # Convertir boolean a integer para SoftDeleteMixin

    
    # Crear alias para la tabla padre
    parent_alias = aliased(Category)
    
    query = select(Category, parent_alias.name.label('parent_name')).outerjoin(
        parent_alias, Category.parent_category_id == parent_alias.id
    ).options(
        selectinload(Category.parent),
        selectinload(Category.children)
    )
    
    # Filtrar por parent_id
    if parent_id is not None:
        query = query.filter(Category.parent_category_id == parent_id)
    else:
        query = query.filter(Category.parent_category_id.is_(None))
    
    # Filtrar por is_active
    query = query.filter(Category.is_active == is_active)
    
    # Ordenar
    query = query.order_by(Category.sort_order.asc(), Category.name.asc())
    
    result = await db.execute(query)
    rows = result.all()
    
    # Procesar resultados y devolver como diccionario
    categories = []
    for row in rows:
        category = row[0]  # El objeto Category
        parent_name = row[1]  # El parent_name
        # Convertir a diccionario manteniendo is_active como integer
        category_dict = {
            "id": category.id,
            "name": category.name,
            "slug": category.slug,
            "description": category.description,
            "parent_category_id": category.parent_category_id,
            "parent_name": parent_name,
            "is_active": category.is_active,  # Mantener como integer (1/0)
            "is_visible": category.is_visible,
            "sort_order": category.sort_order,
            "icon": category.icon,
            "color": category.color,
            "image_url": category.image_url,
            "banner_image": category.banner_image,
            "commission_rate": category.commission_rate,
            "tax_category": category.tax_category,
            "return_policy_days": category.return_policy_days,
            "created_at": category.created_at,
        }
        categories.append(category_dict)
    
    return categories

async def get_categories_paginated(db: AsyncSession, pagination: PaginationParams):
    """Obtener lista de categorías con filtros y paginación usando PaginationParams"""
    parent_alias = aliased(Category)
    query = select(Category, parent_alias.name.label('parent_name')).outerjoin(
        parent_alias, Category.parent_category_id == parent_alias.id
    ).options(
        selectinload(Category.parent),
        selectinload(Category.children)
    )

    # Filtros dinámicos
    if pagination.filters:
        for f in pagination.filters:
            field = getattr(Category, f.field, None)
            if field is not None:
                if f.operator == "ilike":
                    query = query.filter(field.ilike(f"%{f.value}%"))
                elif f.operator == "eq":
                    query = query.filter(field == f.value)
                elif f.operator == "gt":
                    query = query.filter(field > f.value)
                elif f.operator == "lt":
                    query = query.filter(field < f.value)
                elif f.operator == "gte":
                    query = query.filter(field >= f.value)
                elif f.operator == "lte":
                    query = query.filter(field <= f.value)
                elif f.operator == "in":
                    query = query.filter(field.in_(f.value))

    # Búsqueda general
    if pagination.search and pagination.search_fields:
        search_term = f"%{pagination.search}%"
        search_filters = [getattr(Category, field).ilike(search_term) for field in pagination.search_fields if hasattr(Category, field)]
        if search_filters:
            query = query.filter(or_(*search_filters))

    # Ordenamiento
    valid_order_fields = {
        "id": Category.id,
        "name": Category.name,
        "slug": Category.slug,
        "sort_order": Category.sort_order,
        "created_at": Category.created_at,
        "commission_rate": Category.commission_rate,
        "return_policy_days": Category.return_policy_days
    }
    order_field = valid_order_fields.get(pagination.order_by, Category.sort_order)
    if pagination.order_dir and pagination.order_dir.lower() == "desc":
        query = query.order_by(order_field.desc(), Category.name.asc())
    else:
        query = query.order_by(order_field.asc(), Category.name.asc())

    # Paginación
    query = query.offset(pagination.get_offset()).limit(pagination.get_limit())

    result = await db.execute(query)
    rows = result.all()
    categories = []
    for row in rows:
        category = row[0]
        parent_name = row[1]
        # Convertir manualmente a diccionario manteniendo is_active como integer
        category_dict = {
            "id": category.id,
            "name": category.name,
            "slug": category.slug,
            "description": category.description,
            "parent_category_id": category.parent_category_id,
            "parent_name": parent_name,
            "is_active": category.is_active,  # Mantener como integer (1/0)
            "is_visible": category.is_visible,
            "sort_order": category.sort_order,
            "icon": category.icon,
            "color": category.color,
            "image_url": category.image_url,
            "banner_image": category.banner_image,
            "commission_rate": category.commission_rate,
            "tax_category": category.tax_category,
            "return_policy_days": category.return_policy_days,
            "created_at": category.created_at,
        }
        categories.append(category_dict)
    return categories

async def get_categories_count_paginated(db: AsyncSession, pagination: PaginationParams) -> int:
    """Obtener conteo de categorías con filtros usando PaginationParams"""
    query = select(func.count(Category.id))
    
    # Filtros dinámicos
    if pagination.filters:
        for f in pagination.filters:
            field = getattr(Category, f.field, None)
            if field is not None:
                if f.operator == "ilike":
                    query = query.filter(field.ilike(f"%{f.value}%"))
                elif f.operator == "eq":
                    query = query.filter(field == f.value)
                elif f.operator == "gt":
                    query = query.filter(field > f.value)
                elif f.operator == "lt":
                    query = query.filter(field < f.value)
                elif f.operator == "gte":
                    query = query.filter(field >= f.value)
                elif f.operator == "lte":
                    query = query.filter(field <= f.value)
                elif f.operator == "in":
                    query = query.filter(field.in_(f.value))

    # Búsqueda general
    if pagination.search and pagination.search_fields:
        search_term = f"%{pagination.search}%"
        search_filters = [getattr(Category, field).ilike(search_term) for field in pagination.search_fields if hasattr(Category, field)]
        if search_filters:
            query = query.filter(or_(*search_filters))
    
    result = await db.execute(query)
    return result.scalar()

async def get_parent_categories_list(db: AsyncSession) -> List[dict]:
    """Obtener lista de categorías para selector de categoría padre"""
    query = select(Category).filter(Category.is_active == True).order_by(Category.sort_order.asc(), Category.name.asc())
    
    result = await db.execute(query)
    categories = result.scalars().all()
    
    # Convertir a formato simple para selector
    parent_list = []
    for category in categories:
        parent_dict = {
            "id": category.id,
            "name": category.name,
            "is_active": category.is_active  # Mantener como integer (1/0)
        }
        parent_list.append(parent_dict)
    
    return parent_list
