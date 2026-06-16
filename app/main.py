from fastapi import FastAPI, APIRouter
from fastapi.middleware.cors import CORSMiddleware

# Routers v1
from app.routes.router_v1 import router as router_v1

app = FastAPI(
    title="Multinivel Backend API",
    description="Backend API RESTful con FastAPI y PostgreSQL",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.smartwareinnovations.com", "http://localhost:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router_v1, prefix="/api")

# Rutas “globales” (no versionadas)
@app.get("/health")
def health_check():
    return {"status": "ok", "message": "API is running"}

@app.get("/")
def read_root():
    return {
        "message": "Multinivel Backend API",
        "versions": {
            "v1": {
                "base_path": "/api/v1",
                "docs": "/docs",
                "redoc": "/redoc"
            }
        }
    }
