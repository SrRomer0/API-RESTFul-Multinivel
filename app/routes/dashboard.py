from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, cast, String
from app.core.database import get_db
from app.models.user import User
from app.models.product import Product
from app.schemas.dashboard import DashboardStats, StatMetric

router = APIRouter()

from datetime import datetime, timedelta
from app.models.customer import Customer

async def calculate_trend(db: AsyncSession, model, date_column):
    now = datetime.utcnow()
    # Start of this month
    this_month_start = datetime(now.year, now.month, 1)
    # Start of last month
    last_month_year = now.year if now.month > 1 else now.year - 1
    last_month_month = now.month - 1 if now.month > 1 else 12
    last_month_start = datetime(last_month_year, last_month_month, 1)
    
    # Query current month count (new entries)
    q_current = select(func.count(model.id)).where(date_column >= this_month_start)
    res_current = await db.execute(q_current)
    count_current = res_current.scalar() or 0
    
    # Query last month count
    q_last = select(func.count(model.id)).where(
        date_column >= last_month_start,
        date_column < this_month_start
    )
    res_last = await db.execute(q_last)
    count_last = res_last.scalar() or 0
    
    if count_last == 0:
        return 100.0 if count_current > 0 else 0.0
        
    trend = ((count_current - count_last) / count_last) * 100
    return round(trend, 1)

@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """
    Get aggregated statistics for the admin dashboard.
    """
    
    # 1. USERS Logic (Active Users)
    users_query = select(func.count(User.id)).where(
        User.is_active == True,
        cast(User.role, String) != 'admin'
    )
    users_result = await db.execute(users_query)
    total_users = users_result.scalar() or 0
    
    # User Trend (using Customer enrollment date as proxy for growth)
    user_trend = await calculate_trend(db, Customer, Customer.enrollment_date)
    
    # 2. PRODUCTS Logic (Active Products)
    products_query = select(func.count(Product.id)).where(Product.is_active == True)
    products_result = await db.execute(products_query)
    active_products = products_result.scalar() or 0
    
    # Product Trend
    product_trend = await calculate_trend(db, Product, Product.created_at)
    
    return {
        "users": {
            "value": total_users,
            "trend": user_trend
        },
        "income": {
            "value": 12400, # Mocked (No Orders table yet)
            "trend": 8.2
        },
        "products": {
            "value": active_products,
            "trend": product_trend
        },
        "alerts": {
            "value": 7, # Mocked (No Alerts/Logs table yet)
            "trend": -3.0
        }
    }
