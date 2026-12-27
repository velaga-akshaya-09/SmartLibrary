import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

SERVICES_DIR = Path(__file__).resolve().parents[2]
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from app.config import settings
from app.db import ensure_indexes, ping_mongo
from app.routes import router as auth_router
from app.schemas import HealthResponse
from common.errors import register_error_handlers


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        ensure_indexes()
    except Exception:
        # Allow app to boot and report degraded status on /health if DB is temporarily unreachable.
        pass
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Smart Library - Auth, JWT & Borrowing History Service",
        version=settings.service_version,
        description=(
            "Provides Argon2 password hashing, short-lived JWT access tokens + rotating refresh "
            "tokens, role-based access (`student`, `librarian`, `admin`), protected per-user "
            "borrowing history, and MongoDB-backed catalogue records."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_error_handlers(app)
    app.include_router(auth_router)

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check() -> HealthResponse:
        connected = ping_mongo()
        return HealthResponse(
            status="ok" if connected else "degraded",
            service=settings.service_name,
            version=settings.service_version,
            mongo_connected=connected,
            database=settings.mongo_db_name,
        )

    @app.get("/", tags=["Health"])
    async def root() -> dict[str, str]:
        return {"service": settings.service_name, "docs": "/docs", "health": "/health"}

    return app


app = create_app()
