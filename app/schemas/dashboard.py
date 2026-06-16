from pydantic import BaseModel

class StatMetric(BaseModel):
    value: int | float
    trend: float  # Percentage, e.g. 12.5 means +12.5%

class DashboardStats(BaseModel):
    users: StatMetric
    income: StatMetric
    products: StatMetric
    alerts: StatMetric
