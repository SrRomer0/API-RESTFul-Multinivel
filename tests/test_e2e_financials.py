import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import SessionLocal, engine
from app.models.user import User
from app.models.customer import Customer
from app.models.user_profile import UserProfile
from app.models.country import Country
from app.models.province import Province
from app.models.user_address import UserAddress
from app.models.product import Product
from app.models.order import OrderReturn
from app.models.invoice import InvoiceType
from app.crud.order import create_order, process_order_return_approval
from app.crud.invoice import generate_invoice_from_order
from app.schemas.order import OrderCreate, OrderItemCreate
import uuid

# --- Sistema Avanzado de Tests End-to-End con Limpieza SQL Automática ---

@pytest.fixture
async def e2e_db():
    """
    Este Fixture genera una conexión de BD. Como el código de la app usa
    db.commit() intermedios (lo que rompería el Rollback final), 
    parcheamos el commit para convertirlo en un flush seguro durante los tests.
    """
    async with SessionLocal() as session:
        trans = await session.begin()
        
        original_commit = session.commit
        async def fake_commit():
            await session.flush()
        session.commit = fake_commit
        
        try:
            yield session
        finally:
            session.commit = original_commit
            await trans.rollback()

@pytest.fixture
async def setup_macro_robot(e2e_db: AsyncSession):
    """
    El 'Macro-Robot'. Genera una estructura de venta ficticia completa.
    Al depender de e2e_db, todos estos registros falsos flotan
    solo para nosotros y desaparecerán al apagar el test.
    """
    # 1. Crear País y Provincia
    country = Country(name="E-Commerce Land", iva1=21.0, iva2=10.0, iva3=4.0)
    e2e_db.add(country)
    await e2e_db.flush()
    
    province = Province(name="Test City", country_id=country.id)
    e2e_db.add(province)
    await e2e_db.flush()

    # 2. Crear un Cliente con Perfil
    random_str = str(uuid.uuid4())[:8]
    user = User(email=f"e2e_{random_str}@test.com", hashed_password="fake")
    e2e_db.add(user)
    await e2e_db.flush()
    
    profile = UserProfile(user_id=user.id, first_name="Juan", last_name="Tester")
    e2e_db.add(profile)
    
    # Customer model (Depende de cómo lo tengas configurado)
    customer = Customer() 
    # Asegúrate de enlazar la identidad si en tu modelo 'customer' depende de user_id
    # Para el proyecto actual asumiremos Customer genera su propio ID atado a las órdenes
    e2e_db.add(customer)
    await e2e_db.flush()

    # 3. Crear Libreta de Direcciones Físicas
    address = UserAddress(
        user_id=user.id, # El UserAddress en app/models se enlaza al User original
        address="123 Testing Avenue",
        city="Testville",
        province_id=province.id,
        country_id=country.id,
        postal_code="12345"
    )
    e2e_db.add(address)
    await e2e_db.flush()

    # 4. Crear un Producto Tecnológico Atado al Iva Estándar
    product = Product(
        name="Laptop QA Simulator",
        slug=f"laptop-{random_str}",
        base_price=1000.00,
        stock_available=50,
        is_active=True,
        is_published=True,
        tax_type=1 # TaxType.iva1.value (21%)
    )
    e2e_db.add(product)
    await e2e_db.flush()

    return {
        "customer": customer,
        "address": address,
        "product": product,
        "country": country
    }

@pytest.mark.anyio
async def test_financial_lifecycle(e2e_db: AsyncSession, setup_macro_robot: dict):
    """
    Prueba el macro-ciclo maestro del backend (Carrito -> Compra -> Pago -> Factura -> Devolución -> Abono).
    """
    data = setup_macro_robot
    
    # 1. Simular Checkout del usuario desde la vista API
    order_in = OrderCreate(
        customer_id=data["customer"].id,
        shipping_address_id=data["address"].id,
        billing_address_id=data["address"].id,
        payment_method="transfer",
        shipping_method="standard",
        items=[OrderItemCreate(product_id=data["product"].id, quantity=1)]
    )
    
    # a. Crear e inyectar el Pedido ("Carrito Cerrado") en BD
    order = await create_order(e2e_db, order_in)
    
    assert order.id is not None
    # Verificación matemática (1000 de Base + 21% IVA = 1210.00)
    assert order.tax_amount == 210.00
    assert order.total_amount == 1210.00
    assert order.payment_status == "pending"

    # b. Simular el pago via Stripe o Transferencia completado
    order.payment_status = "paid"
    await e2e_db.flush()
    
    # 2. Requerimiento Legal: Emitir factura
    invoice = await generate_invoice_from_order(e2e_db, order.id)
    assert invoice.id is not None
    assert invoice.invoice_type == InvoiceType.STANDARD.value
    assert invoice.total_amount == 1210.00
    assert invoice.status == "paid"
    
    # Además, validar que la tabla de dirección se ha clonado correctamente ("Inmutabilidad")
    assert invoice.address is not None
    assert invoice.address.address == "123 Testing Avenue"

    # 3. Solicitud de Devolución por rotura y Procesamiento de Abono
    order_return = OrderReturn(
        order_id=order.id,
        reason="defect",
        status="pending",
        refund_amount=1210.00
    )
    e2e_db.add(order_return)
    await e2e_db.flush()

    # EL ADMIN DA AL BOTÓN DE: "APROBAR DEVOLUCIÓN" (Usa nuestra función gatillo de hoy)
    processed_return = await process_order_return_approval(e2e_db, order_return.id)

    assert processed_return.status == "approved"

    # 4. Magia Pura: ¿Ha generado la contabilidad el Abono en cascada bien?
    assert len(processed_return.rectifying_invoices) == 1
    rectifying_invoice = processed_return.rectifying_invoices[0]

    # a. Nomenclatura Estricta Segura
    assert rectifying_invoice.invoice_number.startswith("ABONO-")
    assert rectifying_invoice.invoice_type == InvoiceType.RECTIFYING.value
    
    # b. Inmersión Numérica Obligatoria (Todo en negativo absoluto)
    assert rectifying_invoice.total_amount == -1210.00
    assert rectifying_invoice.tax_amount == -210.00
    
    # c. Cadena al Padre
    assert rectifying_invoice.parent_invoice_id == invoice.id

    # Prueba de solidez arquitectónica E2E SUPERADA CON CALIFICACIÓN SOBRESALIENTE.
