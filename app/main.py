from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.presentation.routes.api import router
from app.presentation.routes.web import router as web_router
from app.presentation.schemas.schemas import HealthResponse

STATIC_DIR = Path(__file__).resolve().parent / "presentation" / "static"

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Mock medical insurance CRM backend for Global Excel 5-bot demo. "
    "Three-tier architecture: Presentation (API) → Business (Services) → Data (Repositories/DB).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(router)
app.include_router(web_router)


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check():
    return HealthResponse(status="ok", app_name=settings.app_name, version=settings.app_version)


@app.get("/", tags=["Health"], include_in_schema=False)
def root():
    return RedirectResponse(url="/ui")


@app.get("/api", tags=["Health"])
def api_info():
    return {
        "message": "Insurance CRM Mock API",
        "docs": "/docs",
        "health": "/health",
        "ui": "/ui",
        "api_prefix": settings.api_prefix,
    }
