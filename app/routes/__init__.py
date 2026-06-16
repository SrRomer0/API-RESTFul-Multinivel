from .user import *
from .method2fa import *
from .user_totp import *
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
from app.routes.order import router as order_router
