from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user
from app.crud import customer as customer_crud
from app.schemas.customer import CustomerOut, CustomerCreate, CustomerUpdate, CustomerWithDownline, CustomerHierarchy, CustomerWithUserOut
from app.schemas.pagination import PaginationParams, PaginatedResponse
from app.models.user import User, UserRole
from typing import List, Optional

router = APIRouter()

@router.get("/", response_model=PaginatedResponse[CustomerOut])
async def get_customers(
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    sponsor_id: Optional[int] = Query(None),
    status: Optional[str] = Query(None)
):
    """
    Obtener lista paginada de customers
    """
    pagination = PaginationParams(page=page, page_size=page_size)
    return await customer_crud.get_customers(
        db=db, 
        pagination=pagination,
        sponsor_id=sponsor_id,
        status=status
    )

@router.get("/my/downline", response_model=CustomerHierarchy)
async def get_my_downline(
    levels: int = Query(1, ge=0, le=10, description="Número de niveles (0=todos, 1=solo directos, 2=directos+hijos, etc.)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Obtener el downline jerárquico del customer actual.
    
    Args:
        levels: Número de niveles a incluir:
               - 0 = todos los niveles disponibles (recursivo completo)
               - 1 = solo hijos directos
               - 2 = hijos directos + sus hijos
               - etc.
    
    Solo disponible para usuarios con role customer.
    """
    if current_user.role != UserRole.customer.value:
        raise HTTPException(
            status_code=403, 
            detail="Solo los customers pueden acceder a este endpoint"
        )
    
    # Verificar que el usuario tiene un customer record
    customer = await customer_crud.get_customer(db=db, customer_id=current_user.id)
    if not customer:
        raise HTTPException(
            status_code=404, 
            detail="No tienes un registro de customer asociado"
        )
    
    children = await customer_crud.get_customer_hierarchy_downline(db=db, customer_id=current_user.id, levels=levels)
    return {"children": children}

@router.get(
    "/my/downline/direct",
    response_model=List[CustomerWithUserOut],
    summary="Obtener mi downline directo (lista plana)",
    description="Devuelve una lista plana de todos los clientes patrocinados directamente por el usuario autenticado."
)
async def get_my_direct_downline(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Obtiene la lista de clientes que el usuario actual patrocina directamente.
    """
    if current_user.role != UserRole.customer.value:
        raise HTTPException(
            status_code=403,
            detail="Solo los customers pueden acceder a este endpoint"
        )
    
    # La función get_customer_downline devuelve una lista plana de los patrocinados directos
    direct_downline = await customer_crud.get_customer_downline(db=db, customer_id=current_user.id)
    if not direct_downline:
        return []
    
    return direct_downline

@router.get("/{customer_id}", response_model=CustomerOut)
async def get_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtener un customer por ID
    """
    customer = await customer_crud.get_customer(db=db, customer_id=customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer no encontrado")
    return customer

@router.post("/", response_model=CustomerOut)
async def create_customer(
    customer: CustomerCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Crear un nuevo customer
    """
    try:
        return await customer_crud.create_customer(db=db, customer=customer)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{customer_id}", response_model=CustomerOut)
async def update_customer(
    customer_id: int,
    customer_update: CustomerUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Actualizar un customer
    """
    customer = await customer_crud.update_customer(
        db=db, customer_id=customer_id, customer_update=customer_update
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer no encontrado")
    return customer

@router.delete("/{customer_id}")
async def delete_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Eliminar un customer
    """
    try:
        success = await customer_crud.delete_customer(db=db, customer_id=customer_id)
        if not success:
            raise HTTPException(status_code=404, detail="Customer no encontrado")
        return {"message": "Customer eliminado exitosamente"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/{customer_id}/downline", response_model=CustomerHierarchy)
async def get_customer_downline_hierarchy(
    customer_id: int,
    levels: int = Query(1, ge=0, le=10, description="Número de niveles (0=todos, 1=solo directos, 2=directos+hijos, etc.)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Obtener el downline jerárquico de un customer con niveles específicos.
    
    Args:
        levels: Número de niveles a incluir:
               - 0 = todos los niveles disponibles (recursivo completo)
               - 1 = solo hijos directos
               - 2 = hijos directos + sus hijos
               - etc.
    
    Reglas de autorización:
    - Admin: puede ver el downline de cualquier customer
    - Customer: solo puede ver su propio downline
    """
    # Verificar que el customer existe
    customer = await customer_crud.get_customer(db=db, customer_id=customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer no encontrado")
    
    # Aplicar reglas de autorización
    if current_user.role == UserRole.admin.value:
        # Admin puede ver cualquier downline
        pass
    elif current_user.role == UserRole.customer.value:
        # Customer solo puede ver su propio downline
        if current_user.id != customer_id:
            raise HTTPException(
                status_code=403, 
                detail="Solo puedes ver tu propio downline"
            )
    else:
        raise HTTPException(status_code=403, detail="No autorizado")
    
    children = await customer_crud.get_customer_hierarchy_downline(db=db, customer_id=customer_id, levels=levels)
    return {"children": children}

@router.get("/{customer_id}/upline", response_model=list[CustomerOut])
async def get_customer_upline(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Obtener la cadena de sponsors hacia arriba.
    
    Reglas de autorización:
    - Admin: puede ver el upline de cualquier customer
    - Customer: NO puede ver uplines (acceso denegado)
    """
    # Verificar que el customer existe
    customer = await customer_crud.get_customer(db=db, customer_id=customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer no encontrado")
    
    # Aplicar reglas de autorización
    if current_user.role == UserRole.admin.value:
        # Solo admin puede ver uplines
        pass
    else:
        # Customers no pueden ver uplines
        raise HTTPException(
            status_code=403, 
            detail="Solo los administradores pueden ver uplines"
        )
    
    return await customer_crud.get_customer_upline(db=db, customer_id=customer_id)

@router.get("/user/{user_id}", response_model=CustomerOut)
async def get_customer_by_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Obtener customer por user_id (que ahora es lo mismo que customer_id)
    """
    customer = await customer_crud.get_customer(db=db, customer_id=user_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer no encontrado para este usuario")
    return customer
