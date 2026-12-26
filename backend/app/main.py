"""
ZEROo Local Document Agent — FastAPI Main Application
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes_agent import router as agent_router
from backend.app.api.routes_system import router as system_router
from backend.app.api.routes_toolbox import router as toolbox_router
from backend.app.core.config import settings
from backend.app.core.messages import ApiError
from backend.app.core.session_guard import SessionGuard, page_with_token
from backend.app.core.temp_manager import TempFileManager


@asynccontextmanager
async def lifespan(app: FastAPI):
    TempFileManager.remove_stale(settings.temp_dir_path)
    yield


app = FastAPI(
    lifespan=lifespan,
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Privacy-first local document toolbox and AI agent orchestrator."
)

# No CORS headers on purpose: only the page of this server may read its responses.
app.add_middleware(SessionGuard)

@app.exception_handler(ApiError)
async def api_error_handler(request: Request, error: ApiError):
    return JSONResponse({"error": error.code, "detail": error.detail}, error.status_code)

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, error: RequestValidationError):
    detail = "Isian belum lengkap atau tidak sesuai. Periksa lagi, lalu coba sekali lagi."
    return JSONResponse({"error": "INVALID_INPUT", "detail": detail}, 422)

static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Include routers
app.include_router(system_router)
app.include_router(toolbox_router)
app.include_router(agent_router)

@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    svg_icon = """<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='20' fill='%23121316'/><text x='50%' y='68%' font-size='60' text-anchor='middle' fill='%23e05a47' font-family='monospace' font-weight='bold'>Z</text></svg>"""
    return Response(content=svg_icon, media_type="image/svg+xml")

@app.get("/")
def root():
    index_file = static_dir / "index.html"
    if index_file.exists():
        return HTMLResponse(
            page_with_token(index_file.read_text(encoding="utf-8")),
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0"
            }
        )
    return {
        "app": settings.APP_NAME,
        "version": settings.VERSION,
        "status": "online",
        "mode": "LOCAL_AIR_GAP"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
