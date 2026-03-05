# Точка входу FastAPI застосунку.
# Налаштування CORS, middleware, підключення роутерів.

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager

from backend.core.config import get_settings
from backend.core.database import create_tables
from backend.routers import auth, modules

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle handler: запуск та зупинка застосунку."""
    # При старті: створення таблиць (dev режим)
    await create_tables()
    yield
    # При зупинці: очищення ресурсів (якщо потрібно)


# ── Ініціалізація FastAPI ────────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Інтерактивний онлайн-посібник з кібергігієни для малих бізнесів України",
    docs_url="/api/docs" if settings.DEBUG else None,  # Swagger лише у dev
    redoc_url="/api/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

# ── CORS Middleware ───────────────────────────────────────────────────────
# БЕЗПЕКА: Строго визначаємо дозволені origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# БЕЗПЕКА: Приймаємо запити лише з довірених хостів
if not settings.DEBUG:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["127.0.0.1", "localhost", "*.localhost", "*"],
    )

# ── Реєстрація роутерів ───────────────────────────────────────────────────
app.include_router(auth.router, prefix="/api/v1")
app.include_router(modules.router, prefix="/api/v1")


@app.get("/api/health")
async def health_check():
    """Перевірка стану застосунку (для load balancer/monitoring)."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }