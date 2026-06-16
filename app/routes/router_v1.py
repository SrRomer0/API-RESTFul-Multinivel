from fastapi import APIRouter

from app.routes.user import router as user_router
from app.routes.auth import router as auth_router
from app.routes.method2fa import router as method2fa_router
from app.routes.user_totp import router as user_totp_router
from app.routes import user_profile, user_address
from app.routes.country import router as country_router
from app.routes.province import router as province_router
from app.routes.customer import router as customer_router
from app.routes.company import router as company_router
from app.routes.company_country import router as company_country_router
from app.routes.warehouse import router as warehouse_router
from app.routes.category import router as category_router
from app.routes.product import router as product_router
from app.routes.dashboard import router as dashboard_router
from app.routes.order import router as order_router
from app.routes.invoice import router as invoice_router

router = APIRouter(prefix="/v1")

# Authentication
router.include_router(auth_router,          prefix="/auth",              tags=["authentication"])
router.include_router(method2fa_router,     prefix="/auth/methods",      tags=["authentication"])
router.include_router(user_totp_router,     prefix="/auth/totp",         tags=["authentication"])

# Dashboard
router.include_router(dashboard_router,     prefix="/dashboard",         tags=["dashboard"])

# Users
router.include_router(user_router,          prefix="/users",             tags=["users"])
router.include_router(user_profile.router,  prefix="/user-profiles",     tags=["user-profiles"])
router.include_router(user_address.router,  prefix="/user-addresses",    tags=["user-addresses"])

# Locations
router.include_router(country_router,       prefix="/countries",         tags=["locations"])
router.include_router(province_router,      prefix="/provinces",         tags=["locations"])

# Business
router.include_router(customer_router,      prefix="/customers",         tags=["customers"])
router.include_router(company_router,       prefix="/companies",         tags=["companies"])
router.include_router(company_country_router,prefix="/company-countries",tags=["company-countries"])

# Inventory / Catalog
router.include_router(warehouse_router,     prefix="/warehouses",        tags=["warehouses"])
router.include_router(category_router,      prefix="/categories",        tags=["categories"])
router.include_router(product_router,       prefix="/products",          tags=["products"])

# Sales / Orders
router.include_router(order_router,         prefix="/orders",            tags=["orders"])
router.include_router(invoice_router,       prefix="/invoices",          tags=["invoices"])
