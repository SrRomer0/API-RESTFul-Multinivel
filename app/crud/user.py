from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, or_, cast, String, select
from sqlalchemy.orm import aliased, joinedload, selectinload
from app.models.user import User, UserRole
from app.models.customer import Customer
from app.models.user_profile import UserProfile
from app.models.user_address import UserAddress
from app.schemas.user import UserCreate, UserUpdate, UserOut
from app.schemas.pagination import PaginationParams, PaginatedResponse
from sqlalchemy.exc import IntegrityError
from typing import Optional


async def get_user_by_username(db: AsyncSession, username: str):
    result = await db.execute(select(User).where(User.username == username, User.is_active == True))
    return result.scalars().first()

async def get_user_by_email(db: AsyncSession, email: str):
    result = await db.execute(select(User).where(User.email == email, User.is_active == True))
    return result.scalars().first()

async def get_user_by_username_any_status(db: AsyncSession, username: str):
    result = await db.execute(select(User).where(User.username == username))
    return result.scalars().first()

async def get_user_by_email_any_status(db: AsyncSession, email: str):
    result = await db.execute(select(User).where(User.email == email))
    return result.scalars().first()

async def get_user_by_login_identifier(db: AsyncSession, identifier: str) -> Optional[User]:
    """
    Busca un usuario activo por su username o por su email.
    """
    result = await db.execute(
        select(User).where(
            or_(User.username == identifier, User.email == identifier),
            User.is_active == True
        )
    )
    return result.scalars().first()

async def create_user(db: AsyncSession, user: UserCreate, sponsor_id: Optional[int] = None):
    from app.core.security import get_password_hash
    from app.models.customer import Customer
    from app.schemas.customer import CustomerCreate
    
    print(user)

    db_user = User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        role=str(user.role).split('.')[-1].lower() if user.role else UserRole.customer.value,
        company_id=user.company_id  # <-- FIX: Asignar el company_id desde el schema
    )
    db.add(db_user)


    try:
        await db.commit()
        await db.refresh(db_user)
        
        # Auto-crear customer si el role es customer
        if db_user.role == UserRole.customer.value:
            # Importar aquí para evitar dependencias circulares
            from app.crud.customer import create_customer
            print(sponsor_id)
            try:
                customer_data = CustomerCreate(
                    id=db_user.id,  # user_id se convierte en id del customer
                    sponsor_id=sponsor_id,
                    status="active"
                )
                await create_customer(db=db, customer=customer_data)
            except ValueError as e:
                # Si falla la creación del customer, rollback del user
                await db.delete(db_user)
                await db.commit()
                raise ValueError(f"Error al crear customer: {str(e)}")
        
        # Auto-crear perfil
        # Usar user.name si existe, si no, buscar en el objeto o usar username
        first_name = user.name if hasattr(user, 'name') and user.name else db_user.username
        
        db_profile = UserProfile(
            user_id=db_user.id,
            first_name=first_name
        )
        db.add(db_profile)

        # Auto-crear dirección si se proporciona
        if hasattr(user, 'address') and user.address:
            db_address = UserAddress(
                user_id=db_user.id,
                address=user.address.address,
                city=user.address.city,
                province_id=user.address.province_id,
                country_id=user.address.country_id,
                postal_code=user.address.postal_code,
                type_address=user.address.type_address
            )
            db.add(db_address)

        await db.commit()

        # Asegurar que el objeto esté refrescado y las relaciones básicas accesibles
        await db.refresh(db_user, ["profile", "addresses"])
        return db_user
    except IntegrityError as e:
        print(f"[ERROR][create_user] {e}")  # Log del error real
        await db.rollback()
        return None

async def update_user(db: AsyncSession, db_user: User, user_update: UserUpdate):
    if user_update.username:
        db_user.username = user_update.username
    if user_update.email:
        db_user.email = user_update.email
    if user_update.role:
        db_user.role = user_update.role
    if user_update.is_active is not None:
        db_user.is_active = user_update.is_active
    if user_update.password:
        from app.core.security import get_password_hash
        db_user.hashed_password = get_password_hash(user_update.password)
        
    if user_update.profile:
        from app.models.user import UserProfile
        if not db_user.profile:
            db_user.profile = UserProfile(user_id=db_user.id)
            db.add(db_user.profile)
            
        if user_update.profile.first_name is not None:
            db_user.profile.first_name = user_update.profile.first_name
        if user_update.profile.last_name is not None:
            db_user.profile.last_name = user_update.profile.last_name
        if user_update.profile.birth_date is not None:
            db_user.profile.birth_date = user_update.profile.birth_date
        if user_update.profile.phone is not None:
            db_user.profile.phone = user_update.profile.phone
            
    if user_update.sponsor_id:
        from app.models.customer import Customer
        result = await db.execute(select(Customer).where(Customer.id == db_user.id))
        customer = result.scalars().first()
        if customer:
            customer.sponsor_id = user_update.sponsor_id
            db.add(customer)

    if user_update.addresses:
        for address in user_update.addresses:
            db_user.addresses.append(address)
            db.add(address)
            
    await db.commit()
    await db.refresh(db_user, ["profile", "addresses"])
    return db_user

async def delete_user(db: AsyncSession, db_user: User):
    # Soft delete (el Listener en base.py lo convierte a actualización de campos)
    await db.delete(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user

async def get_users(
    db: AsyncSession, 
    pagination: PaginationParams,
    search: Optional[str] = None,
    username: Optional[str] = None,
    email: Optional[str] = None,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    order_by: Optional[str] = None,
    order_dir: Optional[str] = "asc"
) -> PaginatedResponse[UserOut]:
    """Obtener usuarios con paginación y filtros"""
    
    # Query base con joins para obtener el username del sponsor
    SponsorCustomer = aliased(Customer)
    SponsorUser = aliased(User)
    
    query = select(
        User,
        SponsorUser.username.label("sponsor_username"),
        Customer.sponsor_id.label("sponsor_id") 
    ).outerjoin(
        Customer, User.id == Customer.id
    ).outerjoin(
        SponsorCustomer, Customer.sponsor_id == SponsorCustomer.id
    ).outerjoin(
        SponsorUser, SponsorCustomer.id == SponsorUser.id
    ).options(
        joinedload(User.profile),
        selectinload(User.addresses)
    )
    
    count_query = select(func.count(User.id))
    
    # Aplicar filtros
    if search:
        search_filter = or_(
            User.username.ilike(f"%{search}%"),
            User.email.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    if username:
        query = query.where(User.username.ilike(f"%{username}%"))
        count_query = count_query.where(User.username.ilike(f"%{username}%"))
    
    if email:
        query = query.where(User.email.ilike(f"%{email}%"))
        count_query = count_query.where(User.email.ilike(f"%{email}%"))
    
    if role:
        query = query.where(cast(User.role, String) == role)
        count_query = count_query.where(cast(User.role, String) == role)
    
    if is_active is not None:
        query = query.where(User.is_active == is_active)
        count_query = count_query.where(User.is_active == is_active)
    
    # Aplicar ordenamiento
    if order_by:
        order_column = getattr(User, order_by, User.id)
    else:
        order_column = User.id
        
    if order_dir.lower() == "desc":
        query = query.order_by(order_column.desc())
    else:
        query = query.order_by(order_column.asc())
    
    # Aplicar paginación
    offset = pagination.get_offset()
    limit = pagination.get_limit()
    query = query.offset(offset).limit(limit)
    
    # Ejecutar queries
    result = await db.execute(query)
    rows = result.unique().all()
    
    count_result = await db.execute(count_query)
    total_count = count_result.scalar()
    
    # Preparar los items
    items = []
    for user, sponsor_username, sponsor_id in rows:
        user_out = UserOut.from_orm(user)
        user_out.sponsor_username = sponsor_username
        user_out.sponsor_id = sponsor_id
        
        # Mapear nombre completo para el frontend
        if user.profile:
            user_out.name = f"{user.profile.first_name or ''} {user.profile.last_name or ''}".strip()
            
        items.append(user_out)
        
    # Usar el método create de PaginatedResponse
    return PaginatedResponse.create(
        items=items,
        total=total_count,
        page=pagination.page,
        page_size=pagination.page_size
    )
