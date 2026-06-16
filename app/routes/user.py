from fastapi import APIRouter, Depends, HTTPException, status, Body, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.crud.user import (
    get_user_by_username,
    get_user_by_email,
    get_user_by_username_any_status,
    get_user_by_email_any_status,
    create_user,
    update_user,
    delete_user,
    get_users
)
from app.schemas.user import UserCreate, UserUpdate, UserOut, CustomerRegister
from app.schemas.user_profile import UserProfileOut
from app.schemas.pagination import PaginationParams, PaginatedResponse
from app.models.user import UserRole, User
from sqlalchemy.future import select
from sqlalchemy.orm import joinedload, selectinload
from app.models.customer import Customer

router = APIRouter()

@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED, summary="Crear un nuevo usuario", description="Crea un usuario con rol especificado. Si es admin, puede omitir sponsor_id.", tags=["users"])
async def create_user_view(
    user: UserCreate, 
    sponsor_id: int = Query(None, description="ID del sponsor (requerido para customers)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Crea un usuario nuevo.
    
    - Si el nuevo usuario es ADMIN, heredará la compañía del administrador actual si no se provee sponsor.
    - Para CUSTOMERS, el sponsor_id sigue siendo requerido.
    """
    # Heredar el rol del usuario que crea la cuenta.
    # Null-safe: si user.role viene vacío, usar el rol del current_user.
    if user.role is None:
        inherited_role_str = str(current_user.role).split('.')[-1].lower()
    else:
        inherited_role_str = user.role.value if hasattr(user.role, 'value') else str(user.role).split('.')[-1].lower()

    from app.schemas.user import UserRole as SchemaUserRole
    try:
        user.role = SchemaUserRole(inherited_role_str)
    except ValueError:
        user.role = SchemaUserRole.customer

    is_creating_admin = user.role == SchemaUserRole.admin

    if not sponsor_id:
        if is_creating_admin:
            user.company_id = current_user.company_id
        else:
            raise HTTPException(status_code=400, detail="A sponsor_id is required to create a new customer.")
    else:
        # --- Obtener company_id del sponsor ---
        sponsor = await db.get(User, sponsor_id)
        if not sponsor:
            raise HTTPException(status_code=400, detail=f"Sponsor with id {sponsor_id} not found.")
        if not sponsor.company_id:
            raise HTTPException(status_code=400, detail=f"Sponsor with id {sponsor_id} is not associated with a company.")
        user.company_id = sponsor.company_id 

    db_user = await get_user_by_username_any_status(db, user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    db_user = await get_user_by_email_any_status(db, user.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_obj = await create_user(db, user, sponsor_id)
    if not user_obj:
        raise HTTPException(status_code=500, detail="Error creating user")
    
    # Obtener el username del sponsor para la respuesta de forma segura
    sponsor_name = current_user.username # Valor por defecto (si es admin sin id)
    if sponsor_id:
        # Ya validamos que existe arriba, pero lo traemos de nuevo o usamos el objeto si estuviera en scope
        s = await db.get(User, sponsor_id)
        if s:
            sponsor_name = s.username

    # Mapear a UserOut manualmente para evitar que Pydantic dispare lazy loads
    return UserOut(
        id=user_obj.id,
        username=user_obj.username,
        email=user_obj.email,
        role=user_obj.role,
        is_active=user_obj.is_active,
        sponsor_id=sponsor_id,
        sponsor_username=sponsor_name,
        profile=UserProfileOut.from_orm(user_obj.profile) if user_obj.profile else None,
        addresses=[],
        name=user_obj.username
    )

@router.get("/", response_model=PaginatedResponse[UserOut], summary="Listar usuarios", description="Devuelve una lista de usuarios activos paginada. Requiere autenticación.", tags=["users"])
async def read_users(
    page: int = Query(1, ge=1, description="Número de página"),
    page_size: int = Query(10, ge=1, le=100, description="Elementos por página"),
    search: str = Query("", description="Búsqueda por nombre, email o username"),
    order_by: str = Query("id", description="Campo para ordenar"),
    order_dir: str = Query("asc", description="Dirección del ordenamiento (asc/desc)"),
    username: str = Query("", description="Filtrar por username"),
    email: str = Query("", description="Filtrar por email"),
    role: str = Query("", description="Filtrar por rol (admin/customer)"),
    is_active: bool = Query(None, description="Filtrar por estado activo"),
    db: AsyncSession = Depends(get_db), 
    current_user = Depends(get_current_user)
):
    """Lista todos los usuarios con paginación y filtros (solo admin)."""
    if current_user.role != UserRole.admin.value:
        raise HTTPException(status_code=403, detail="Solo un admin puede listar usuarios")
    
    pagination = PaginationParams(page=page, page_size=page_size)
    return await get_users(
        db=db,
        pagination=pagination,
        search=search if search else None,
        username=username if username else None,
        email=email if email else None,
        role=role if role else None,
        is_active=is_active,
        order_by=order_by,
        order_dir=order_dir
    )

@router.get("/{user_id}", response_model=UserOut, summary="Obtener usuario por ID", description="Devuelve los datos de un usuario por su ID. Requiere autenticación.", tags=["users"])
async def read_user(user_id: int, db: AsyncSession = Depends(get_db)):
    """Obtiene un usuario por su ID."""
    stmt = (
        select(User)
        .where(User.id == user_id, User.is_active == True)
        .options(
            joinedload(User.profile),
            selectinload(User.addresses)
        )
    )
    result = await db.execute(stmt)
    user = result.unique().scalars().first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Obtener info del sponsor si es un customer
    sponsor_id = None
    sponsor_username = None
    
    # Intentar obtener el registro de customer para ver el sponsor
    customer_result = await db.execute(select(Customer).where(Customer.id == user.id))
    customer = customer_result.scalars().first()
    if customer and customer.sponsor_id:
        sponsor_id = customer.sponsor_id
        sponsor_result = await db.execute(select(User).where(User.id == customer.sponsor_id))
        sponsor = sponsor_result.scalars().first()
        if sponsor:
            sponsor_username = sponsor.username

    user_out = UserOut.from_orm(user)
    user_out.sponsor_id = sponsor_id
    user_out.sponsor_username = sponsor_username
    
    # Mapear nombre completo
    if user.profile:
        user_out.name = f"{user.profile.first_name or ''} {user.profile.last_name or ''}".strip()
        
    return user_out

@router.put("/me", response_model=UserOut, summary="Actualizar mi perfil", description="Permite a un usuario actualizar su propio perfil.", tags=["users"])
async def update_own_user(user_update: UserUpdate, db: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    # Usar ORM para obtener el usuario con relaciones
    stmt = (
        select(User)
        .where(User.id == current_user.id)
        .options(joinedload(User.profile), selectinload(User.addresses))
    )
    result = await db.execute(stmt)
    db_user_obj = result.unique().scalars().first()
    
    if not db_user_obj:
        raise HTTPException(status_code=404, detail="User not found")
    
    await update_user(db, db_user_obj, user_update)
    
    # Re-cargar para asegurar que todo está en memoria antes de la respuesta
    await db.refresh(db_user_obj, ["profile", "addresses"])
    
    # Obtener info del sponsor
    sponsor_id = None
    sponsor_username = None
    customer_result = await db.execute(select(Customer).where(Customer.id == db_user_obj.id))
    customer = customer_result.scalars().first()
    if customer and customer.sponsor_id:
        sponsor_id = customer.sponsor_id
        sponsor_result = await db.execute(select(User).where(User.id == customer.sponsor_id))
        sponsor = sponsor_result.scalars().first()
        if sponsor:
            sponsor_username = sponsor.username

    user_out = UserOut.from_orm(db_user_obj)
    user_out.sponsor_id = sponsor_id
    user_out.sponsor_username = sponsor_username
    if db_user_obj.profile:
        user_out.name = f"{db_user_obj.profile.first_name or ''} {db_user_obj.profile.last_name or ''}".strip()
    
    return user_out

@router.put("/{user_id}", response_model=UserOut, summary="Actualizar usuario (solo admin)", description="Permite a un admin actualizar cualquier usuario proporcionando el user_id.", tags=["users"])
async def update_user_admin(user_id: int, user_update: UserUpdate, db: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    # Usar ORM para obtener el usuario con relaciones
    stmt = (
        select(User)
        .where(User.id == user_id)
        .options(joinedload(User.profile), selectinload(User.addresses))
    )
    result = await db.execute(stmt)
    db_user_obj = result.unique().scalars().first()

    if not db_user_obj:
        raise HTTPException(status_code=404, detail="User not found")
    
    await update_user(db, db_user_obj, user_update)
    
    # Re-cargar para asegurar memoria
    await db.refresh(db_user_obj, ["profile", "addresses"])
    
    # Info del sponsor
    sponsor_id = None
    sponsor_username = None
    customer_result = await db.execute(select(Customer).where(Customer.id == db_user_obj.id))
    customer = customer_result.scalars().first()
    if customer and customer.sponsor_id:
        sponsor_id = customer.sponsor_id
        sponsor_result = await db.execute(select(User).where(User.id == customer.sponsor_id))
        sponsor = sponsor_result.scalars().first()
        if sponsor:
            sponsor_username = sponsor.username

    user_out = UserOut.from_orm(db_user_obj)
    user_out.sponsor_id = sponsor_id
    user_out.sponsor_username = sponsor_username
    if db_user_obj.profile:
        user_out.name = f"{db_user_obj.profile.first_name or ''} {db_user_obj.profile.last_name or ''}".strip()
    
    return user_out

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar usuario (soft delete)", description="Elimina lógicamente un usuario por su ID. Requiere autenticación.", tags=["users"])
async def delete_user_view(user_id: int, db: AsyncSession = Depends(get_db)):
    """Elimina lógicamente un usuario (soft delete)."""
    result = await db.execute(select(User).where(User.id == user_id, User.is_active == True))
    db_user = result.scalars().first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    await delete_user(db, db_user)
    return None

@router.post("/search", response_model=PaginatedResponse[UserOut], summary="Búsqueda avanzada de usuarios", description="Búsqueda avanzada con filtros complejos", tags=["users"])
async def search_users(
    search_params: dict = Body(...),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """Búsqueda avanzada de usuarios con filtros complejos (solo admin)."""
    if current_user.role != UserRole.admin.value:
        raise HTTPException(status_code=403, detail="Solo un admin puede buscar usuarios")
    
    # Extraer parámetros
    page = search_params.get("page", 1)
    page_size = search_params.get("page_size", 10)
    search = search_params.get("search", "")
    order_by = search_params.get("order_by", "id")
    order_dir = search_params.get("order_dir", "asc")
    
    pagination = PaginationParams(page=page, page_size=page_size)
    return await get_users(
        db=db,
        pagination=pagination,
        search=search if search else None,
        username=search_params.get("username", "") if search_params.get("username") else None,
        email=search_params.get("email", "") if search_params.get("email") else None,
        role=search_params.get("role", "") if search_params.get("role") else None,
        is_active=search_params.get("is_active"),
        order_by=order_by,
        order_dir=order_dir
    )

@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED, summary="Registrar nuevo customer", description="Crea un usuario customer con sponsor_id en el body del request.", tags=["customers", "users"])
async def register_customer(
    customer_data: CustomerRegister,
    db: AsyncSession = Depends(get_db)
):
    """
    Registra un nuevo customer con sponsor_id incluido en el body.
    
    - Si es el primer customer del sistema, sponsor_id puede ser None
    - Para el resto de customers, sponsor_id es requerido
    - El sponsor debe ser un customer válido y activo
    """
    # --- FIX: Obtener company_id del sponsor ---
    sponsor_id = customer_data.sponsor_id
    if not sponsor_id:
        raise HTTPException(status_code=400, detail="A sponsor_id is required to create a new user.")

    sponsor = await db.get(User, sponsor_id)
    if not sponsor:
        raise HTTPException(status_code=400, detail=f"Sponsor with id {sponsor_id} not found.")
    if not sponsor.company_id:
        raise HTTPException(status_code=400, detail=f"Sponsor with id {sponsor_id} is not associated with a company.")

    # Verificar que el username no esté registrado
    db_user = await get_user_by_username_any_status(db, customer_data.username)
    if db_user:
        raise HTTPException(status_code=400, detail="Username already registered")
    # Verificar que el email no esté registrado
    db_user = await get_user_by_email_any_status(db, customer_data.email)
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    try:
        user_create = UserCreate(
            username=customer_data.username,
            email=customer_data.email,
            password=customer_data.password,
            company_id=sponsor.company_id  # Asignar el company_id del sponsor
        )
        user_obj = await create_user(db, user_create, customer_data.sponsor_id)
        if not user_obj:
            raise HTTPException(status_code=500, detail="Error creating user")
            
        # Mapear a UserOut manualmente para evitar MissingGreenlet
        return UserOut(
            id=user_obj.id,
            username=user_obj.username,
            email=user_obj.email,
            role=user_obj.role,
            is_active=user_obj.is_active,
            sponsor_id=customer_data.sponsor_id,
            sponsor_username=sponsor.username,
            profile=UserProfileOut.from_orm(user_obj.profile) if user_obj.profile else None,
            addresses=[],
            name=user_obj.username
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
