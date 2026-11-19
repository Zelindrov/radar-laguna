from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.seed import seed_initial_data
from app.routers import admin, analytics, auth, events, ferry, news, notices, places, weather

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Garante importação de todos os modelos declarativos
    import app.models  # noqa: F401

    # Cria todas as tabelas no banco de dados configurado (SQLite ou PostgreSQL)
    Base.metadata.create_all(bind=engine)

    # Migração defensiva para SQLite local: adiciona coluna direction caso tabela já existisse
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "ALTER TABLE ferry_reports ADD COLUMN direction VARCHAR(50) DEFAULT 'center_to_barra'"
                )
            )
    except Exception:
        # Se a coluna já existir, ignora
        pass

    # População inicial idempotente (Admin, Praias, Tarifas, Eventos, Lugares, Avisos e Notícias)
    with SessionLocal() as db:
        seed_initial_data(db)

    yield


is_production = settings.environment.strip().lower() == "production"

app = FastAPI(
    title=settings.app_name,
    description="API de Utilidade Pública, Eventos, Clima e Guia Local de Laguna, SC.",
    version="0.3.0",
    lifespan=lifespan,
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
    openapi_url=None if is_production else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

# -----------------------------------------------------------------------------
# Registro dos Routers da API (rotas diretas e prefixadas com /api/v1)
# -----------------------------------------------------------------------------
ROUTERS = (
    auth.router,
    ferry.router,
    weather.router,
    events.router,
    places.router,
    notices.router,
    news.router,
    admin.router,
    analytics.router,
)

for router in ROUTERS:
    app.include_router(router)
    app.include_router(router, prefix="/api/v1")


@app.get("/", tags=["Health"])
def root():
    return {
        "service": settings.app_name,
        "status": "online",
        "version": "0.3.0",
        "docs": None if is_production else "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "environment": settings.environment,
    }
