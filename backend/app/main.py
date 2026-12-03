import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect, text

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.seed import seed_initial_data
from app.routers import admin, analytics, auth, events, ferry, news, notices, places, weather

logger = logging.getLogger(__name__)
settings = get_settings()


def _ensure_column(table_name: str, column_name: str, ddl_sql: str) -> None:
    inspector = inspect(engine)
    if not inspector.has_table(table_name):
        return
    existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
    if column_name not in existing_cols:
        with engine.begin() as conn:
            conn.execute(text(ddl_sql))


def _initialize_database_with_retry(max_attempts: int = 3) -> None:
    import app.models

    for attempt in range(1, max_attempts + 1):
        try:
            Base.metadata.create_all(bind=engine)
            _ensure_column(
                "ferry_reports",
                "direction",
                "ALTER TABLE ferry_reports ADD COLUMN direction VARCHAR(50) DEFAULT 'center_to_barra'",
            )
            _ensure_column(
                "ferry_tariffs",
                "resident_price",
                "ALTER TABLE ferry_tariffs ADD COLUMN resident_price NUMERIC(10, 2)",
            )
            with SessionLocal() as db:
                seed_initial_data(db)
            return
        except Exception as exc:
            logger.warning("Tentativa %d/%d de inicialização do banco falhou: %s", attempt, max_attempts, exc)
            if attempt == max_attempts:
                raise
            time.sleep(2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _initialize_database_with_retry()
    yield


is_production = settings.environment.strip().lower() == "production"
cors_origins = settings.cors_origins_list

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
    allow_origins=cors_origins,
    allow_credentials="*" not in cors_origins,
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


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Erro interno não tratado em %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Erro interno no servidor."},
    )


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
    app.include_router(router, prefix="/api")
    app.include_router(router, prefix="/api/v1")


@app.get("/", tags=["Health"])
@app.head("/", include_in_schema=False)
def root():
    return {
        "service": settings.app_name,
        "status": "online",
        "version": "0.3.0",
        "docs": None if is_production else "/docs",
    }


@app.get("/health", tags=["Health"])
@app.head("/health", include_in_schema=False)
def health_check():
    return {
        "status": "ok",
        "environment": settings.environment,
    }


@app.get("/ping", tags=["Health"])
@app.get("/api/ping", include_in_schema=False)
@app.get("/api/v1/ping", include_in_schema=False)
@app.head("/ping", include_in_schema=False)
@app.head("/api/ping", include_in_schema=False)
@app.head("/api/v1/ping", include_in_schema=False)
def ping():
    return {"status": "online"}
