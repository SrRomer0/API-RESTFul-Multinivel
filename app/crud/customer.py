from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func, and_
from app.models.customer import Customer
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerUpdate
from app.schemas.pagination import PaginationParams, PaginatedResponse
from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError
from typing import Optional

async def get_customer(db: AsyncSession, customer_id: int) -> Optional[Customer]:
    result = await db.execute(select(Customer).where(Customer.id == customer_id))
    return result.scalars().first()

async def get_customer_by_user_id(db: AsyncSession, user_id: int) -> Optional[Customer]:
    result = await db.execute(select(Customer).where(Customer.id == user_id))
    return result.scalars().first()

async def get_customers(
    db: AsyncSession, 
    pagination: PaginationParams,
    sponsor_id: Optional[int] = None,
    status: Optional[str] = None
):
    # Base query - ya no necesitamos join con users porque id = user_id
    query = select(Customer)
    
    # Aplicar filtros específicos
    conditions = []
    if sponsor_id is not None:
        conditions.append(Customer.sponsor_id == sponsor_id)
    
    if status:
        conditions.append(Customer.status == status)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # Contar total de registros
    count_query = select(func.count(Customer.id))
    if conditions:
        count_query = count_query.where(and_(*conditions))
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    # Obtener registros paginados
    result = await db.execute(
        query
        .offset(pagination.get_offset())
        .limit(pagination.get_limit())
    )
    customers = result.scalars().all()
    
    return PaginatedResponse.create(
        items=customers,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size
    )

async def create_customer(db: AsyncSession, customer: CustomerCreate) -> Customer:
    # Validar que el usuario existe y es customer
    user_result = await db.execute(select(User).where(User.id == customer.id))
    user = user_result.scalars().first()
    if not user:
        raise ValueError("Usuario no encontrado")
    
    if user.role != "customer":
        raise ValueError("Solo los usuarios con role 'customer' pueden tener un registro de customer")
    
    # Validar que no existe ya un customer para este usuario
    existing_customer = await get_customer_by_user_id(db, customer.id)
    if existing_customer:
        raise ValueError("Este usuario ya tiene un registro de customer")
    
    print("sponsor" , customer.sponsor_id)

    # Validar sponsor si se proporciona
    if customer.sponsor_id:
        sponsor = await get_customer(db, customer.sponsor_id)
        if not sponsor:
            raise ValueError("Sponsor no encontrado")
        
        if sponsor.id == customer.id:
            raise ValueError("Un customer no puede ser sponsor de sí mismo")
    else:
        # Validar que solo puede haber un customer sin sponsor
        root_result = await db.execute(select(Customer).where(Customer.sponsor_id.is_(None)))
        root_customer = root_result.scalars().first()
        if root_customer:
            raise ValueError("Solo puede haber un customer sin sponsor (el primero)")
    
    # Crear customer con id = user_id
    db_customer = Customer(
        id=customer.id,
        sponsor_id=customer.sponsor_id,
        status=customer.status
    )
    db.add(db_customer)
    try:
        await db.commit()
        await db.refresh(db_customer)
        return db_customer
    except IntegrityError as e:
        print(f"[ERROR][create_customer] {e}")
        await db.rollback()
        raise ValueError("Error al crear customer")

async def update_customer(db: AsyncSession, customer_id: int, customer_update: CustomerUpdate) -> Optional[Customer]:
    db_customer = await get_customer(db, customer_id)
    if not db_customer:
        return None
    
    update_data = customer_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_customer, field, value)
    
    try:
        await db.commit()
        await db.refresh(db_customer)
        return db_customer
    except IntegrityError as e:
        print(f"[ERROR][update_customer] {e}")
        await db.rollback()
        return None

async def delete_customer(db: AsyncSession, customer_id: int) -> bool:
    db_customer = await get_customer(db, customer_id)
    if not db_customer:
        return False
    
    # Verificar que no tiene downline activos
    downline_result = await db.execute(
        select(func.count(Customer.id)).where(Customer.sponsor_id == customer_id)
    )
    downline_count = downline_result.scalar()
    if downline_count > 0:
        raise ValueError("No se puede eliminar un customer que tiene downline")
    
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_customer)
    await db.commit()
    return True

async def get_customer_downline(db: AsyncSession, customer_id: int) -> list[Customer]:
    """Obtener todos los customers patrocinados directamente por este customer"""
    stmt = (
        select(Customer)
        .where(Customer.sponsor_id == customer_id)
        .options(joinedload(Customer.user))
    )
    result = await db.execute(stmt)
    return result.scalars().unique().all()

async def get_customer_complete_downline(db: AsyncSession, customer_id: int) -> list[Customer]:
    """Obtener todo el downline completo (recursivo) de un customer"""
    all_downline = []
    
    async def get_downline_recursive(current_id: int):
        # Obtener downline directo
        direct_downline = await get_customer_downline(db, current_id)
        
        for customer in direct_downline:
            all_downline.append(customer)
            # Recursivamente obtener el downline de cada customer
            await get_downline_recursive(customer.id)
    
    await get_downline_recursive(customer_id)
    return all_downline

async def get_customer_hierarchy_downline(db: AsyncSession, customer_id: int, levels: int) -> list:
    """
    Obtener el downline jerárquico de un customer con niveles específicos
    
    Args:
        customer_id: ID del customer
        levels: Número de niveles a incluir
               - 0 = todos los niveles disponibles (recursivo completo)
               - 1 = solo directos
               - 2 = directos + sus hijos, etc.
    
    Returns:
        Lista de diccionarios con la estructura jerárquica.
    """
    if levels < 0:
        return []

    async def build_hierarchy(current_id: int, remaining_levels: int) -> list:
        # Condición de parada: si los niveles son limitados y ya no quedan, se detiene.
        if remaining_levels == 0:
            return []

        stmt = select(Customer).where(Customer.sponsor_id == current_id).options(joinedload(Customer.user))
        result_query = await db.execute(stmt)
        direct_downline = result_query.scalars().unique().all()

        result = []
        for customer in direct_downline:
            # Para la llamada recursiva, se decrementa el nivel si no es ilimitado.
            next_remaining_levels = remaining_levels - 1 if remaining_levels > 0 else -1

            customer_dict = {
                "id": customer.id,
                "sponsor_id": customer.sponsor_id,
                "enrollment_date": customer.enrollment_date,
                "status": customer.status,
                "is_active": customer.is_active,
                "deleted_at": customer.deleted_at,
                "deleted_by": customer.deleted_by,
                "user": customer.user,
                "children": await build_hierarchy(customer.id, next_remaining_levels)
            }
            result.append(customer_dict)
        
        return result

    # Se usa -1 para representar niveles ilimitados en la función recursiva.
    initial_levels = -1 if levels == 0 else levels
    return await build_hierarchy(customer_id, initial_levels)

async def get_customer_upline(db: AsyncSession, customer_id: int) -> list[Customer]:
    """Obtener toda la cadena de sponsors hacia arriba, con su info de usuario."""
    upline = []
    current_id = customer_id

    # Obtener el sponsor_id inicial
    initial_customer = await db.get(Customer, current_id)
    if not initial_customer:
        return []
    
    current_sponsor_id = initial_customer.sponsor_id

    while current_sponsor_id:
        stmt = (
            select(Customer)
            .where(Customer.id == current_sponsor_id)
            .options(joinedload(Customer.user))
        )
        result = await db.execute(stmt)
        sponsor = result.scalars().unique().first()

        if sponsor:
            upline.append(sponsor)
            current_sponsor_id = sponsor.sponsor_id
        else:
            break
    
    return upline
