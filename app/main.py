from pathlib import Path
import hmac

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.presentation.routes.api import router
from app.presentation.routes.bot_tools import router as bot_tools_router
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
    allow_origins=settings.cors_origin_list,
    allow_credentials=settings.cors_origin_list != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def api_key_auth(request: Request, call_next):
    """Protect CRM APIs only when CRM_API_KEY is configured."""
    if (
        request.method != "OPTIONS"
        and request.url.path.startswith(settings.api_prefix)
        and settings.crm_api_key
    ):
        supplied_key = request.headers.get("X-API-Key", "")
        if not hmac.compare_digest(supplied_key, settings.crm_api_key):
            return JSONResponse(status_code=401, content={"detail": "Invalid or missing API key"})
    return await call_next(request)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(router)
app.include_router(bot_tools_router)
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
