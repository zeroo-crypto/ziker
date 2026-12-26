"""
ZEROo Local Document Agent — System & Status Endpoints
"""

from pathlib import Path
from typing import Optional

import pymupdf
from fastapi import APIRouter
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.messages import ApiError, reason_of
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.engine.ocr.ocr_engine import ocr_engine
from backend.app.engine.office.office_converter import office_converter
from backend.app.privacy.audit_logger import audit_logger

router = APIRouter(prefix="/api/system", tags=["System"])

@router.get("/health")
def get_system_health():
    """
    Returns runtime environment health, local engines status, and privacy boundaries.
    """
    return {
        "status": "healthy",
        "app_name": settings.APP_NAME,
        "version": settings.VERSION,
        "privacy": {
            "air_gap_mode": settings.AIR_GAP_MODE,
            "allow_cloud_ai": settings.ALLOW_CLOUD_AI
        },
        "engines": {
            "pymupdf_version": pymupdf.__version__,
            "ocr_available": ocr_engine.is_ocr_available(),
            "office_conversion": office_converter.get_status()
        },
        "sandbox": {
            "workspace_root": str(settings.WORKSPACE_ROOT),
            "allowed_roots": [str(r) for r in settings.ALLOWED_ROOTS]
        }
    }

@router.get("/history")
def get_audit_history(limit: int = 50):
    """
    Returns zero-content operational history. A failed operation also carries the reason in words.
    """
    return {
        "records": [
            {**record, "reason": None if record.get("success") else reason_of(record.get("error_code"))}
            for record in audit_logger.get_recent_history(limit=limit)
        ]
    }

@router.delete("/history")
def clear_audit_history():
    """
    Deletes the audit log. The page asks the user for confirmation first (ADR-003).
    """
    try:
        audit_logger.clear()
    except OSError as error:
        raise ApiError(ToolExecutionError(str(error), "FILE_IN_USE", file=audit_logger.log_file.name)) from error
    return {"records": []}

class AllowRootRequest(BaseModel):
    path: str

@router.post("/allow-root")
def add_allowed_root_endpoint(req: AllowRootRequest):
    """
    Authorizes an additional filesystem root directory for document processing.
    """
    p = Path(req.path).resolve()
    if not p.exists():
        return {"error": "Path does not exist", "path": str(p)}
    settings.add_allowed_root(p)
    return {
        "status": "ok",
        "added": str(p),
        "allowed_roots": [str(r) for r in settings.ALLOWED_ROOTS]
    }

@router.get("/download-file")
def download_system_file(path: str, filename: Optional[str] = None):
    """
    Safely downloads a generated file within allowed sandboxed roots.
    """
    try:
        safe_path = PathSanitizer.validate_safe_path(Path(path), must_exist=True)
        if not safe_path.is_file():
            raise ToolExecutionError("Target path is not a file.", "FILE_MISSING", file=safe_path.name)
    except Exception as e:
        raise ApiError(e) from e
    return FileResponse(str(safe_path), filename=filename or safe_path.name)
