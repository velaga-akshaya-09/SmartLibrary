import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure shared `common` package is importable when running locally outside Docker.
SERVICES_DIR = Path(__file__).resolve().parents[2]
if str(SERVICES_DIR) not in sys.path:
    sys.path.insert(0, str(SERVICES_DIR))

from app.config import settings
from app.routes import router as module1_router
from app.schemas import HealthResponse
from common.errors import register_error_handlers


def create_app() -> FastAPI:
    app = FastAPI(
        title="Smart Library - Module 1: Multimodal AI Service",
        version=settings.service_version,
        description=(
            "Problem Statement #31 (Library Services) - Module 1.\n\n"
            "Provides Pydantic-validated JSON endpoints for **Text**, **Audio**, **Video**, "
            "and **Image** modalities using Google Gemini, plus uniform JSON error handling "
            "and shared JWT + role validation."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_error_handlers(app)
    app.include_router(module1_router)

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check() -> HealthResponse:
        return HealthResponse(
            status="ok" if settings.gemini_api_key else "degraded",
            service=settings.service_name,
            version=settings.service_version,
            gemini_configured=bool(settings.gemini_api_key),
            model=settings.gemini_model,
            auth_enabled=settings.auth_enabled,
        )

    @app.get("/", tags=["Health"])
    async def root() -> dict[str, str]:
        return {
            "service": settings.service_name,
            "docs": "/docs",
            "health": "/health",
        }

    return app


app = create_app()
