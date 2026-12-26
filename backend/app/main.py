"""
ZEROo Local Document Agent — FastAPI Main Application
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.api.routes_agent import router as agent_router
from backend.app.api.routes_system import router as system_router
from backend.app.api.routes_toolbox import router as toolbox_router
from backend.app.core.config import settings
from backend.app.core.exceptions import (
    PathSecurityViolation,
    PermissionDeniedError,
    PrivacyViolationError,
    ToolExecutionError,
    VerificationError,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Privacy-first local document toolbox and AI agent orchestrator."
)

# Strict CORS: Only local loopback connections
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8765",
        "http://127.0.0.1:8765",
        "http://localhost:4173",
        "http://127.0.0.1:4173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
@app.exception_handler(PathSecurityViolation)
async def path_security_handler(request: Request, exc: PathSecurityViolation):
    return JSONResponse(
        status_code=403,
        content={"error": "SECURITY_VIOLATION", "detail": str(exc)}
    )

@app.exception_handler(PermissionDeniedError)
async def permission_denied_handler(request: Request, exc: PermissionDeniedError):
    return JSONResponse(
        status_code=403,
        content={"error": "PERMISSION_DENIED", "detail": str(exc), "requires_confirmation": True}
    )

@app.exception_handler(PrivacyViolationError)
async def privacy_violation_handler(request: Request, exc: PrivacyViolationError):
    return JSONResponse(
        status_code=403,
        content={"error": "PRIVACY_VIOLATION", "detail": str(exc)}
    )

from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, Response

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
        return FileResponse(
            str(index_file),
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
