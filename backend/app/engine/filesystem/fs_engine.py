"""
ZEROo Local Document Agent — Sandboxed & Controlled File System Engine
"""

import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from natsort import natsorted
import send2trash

from backend.app.core.config import settings
from backend.app.core.exceptions import (
    PathSecurityViolation,
    PermissionDeniedError,
    ToolExecutionError,
    VerificationError,
)
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import ActionClass, ToolResult
from backend.app.privacy.audit_logger import audit_logger

class FileSystemEngine:
    """
    Controlled, secure filesystem engine operating strictly within allowed sandbox boundaries.
    """

    def __init__(self, temp_manager: Optional[TempFileManager] = None):
        self.temp_manager = temp_manager or TempFileManager()

    def list_directory(
        self,
        dir_path: Path,
        recursive: bool = False,
        max_depth: int = 3
    ) -> ToolResult:
        """
        Lists files and metadata within an allowed directory.
        """
        t0 = time.time()
        safe_dir = PathSanitizer.validate_safe_path(dir_path, must_exist=True)
        if not safe_dir.is_dir():
            raise ToolExecutionError(f"Target '{safe_dir}' is not a directory.")

        results: List[Dict[str, Any]] = []

        def _scan(current_dir: Path, current_depth: int):
            if current_depth > max_depth:
                return
            try:
                for entry in current_dir.iterdir():
                    if entry.name.startswith("."):
                        continue  # Skip hidden files
                    if entry.is_file():
                        stat = entry.stat()
                        results.append({
                            "name": entry.name,
                            "path": str(entry.resolve()),
                            "size_bytes": stat.st_size,
                            "mtime": stat.st_mtime,
                            "extension": entry.suffix.lower(),
                            "is_dir": False
                        })
                    elif entry.is_dir() and recursive:
                        _scan(entry, current_depth + 1)
            except PermissionError:
                pass

        _scan(safe_dir, 1)
        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="fs_list_dir",
            data={"files": results, "count": len(results)},
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "items_scanned": len(results)}
        )

    def filter_files(
        self,
        files: List[Dict[str, Any]],
        extensions: Optional[List[str]] = None,
        min_size_bytes: Optional[int] = None,
        max_size_bytes: Optional[int] = None,
        name_contains: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Filters a list of file metadata dictionaries.
        """
        filtered = []
        ext_set = {ext.lower() if ext.startswith(".") else f".{ext.lower()}" for ext in extensions} if extensions else None

        for f in files:
            ext = f.get("extension", "").lower()
            if ext_set and ext not in ext_set:
                continue

            size = f.get("size_bytes", 0)
            if min_size_bytes is not None and size < min_size_bytes:
                continue
            if max_size_bytes is not None and size > max_size_bytes:
                continue

            name = f.get("name", "")
            if name_contains and name_contains.lower() not in name.lower():
                continue

            filtered.append(f)

        return filtered

    def sort_files(
        self,
        files: List[Dict[str, Any]],
        by: str = "name",
        descending: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Deterministically sorts file metadata dictionaries.
        Supports natural sorting for filenames.
        """
        if by == "name":
            return natsorted(files, key=lambda x: x.get("name", ""), reverse=descending)
        elif by == "size":
            return sorted(files, key=lambda x: x.get("size_bytes", 0), reverse=descending)
        elif by == "mtime":
            return sorted(files, key=lambda x: x.get("mtime", 0.0), reverse=descending)
        elif by == "extension":
            return sorted(files, key=lambda x: x.get("extension", ""), reverse=descending)
        return files

    def safe_copy(self, source: Path, destination: Path) -> ToolResult:
        """
        Safely copies a file within the sandbox using atomic write.
        """
        t0 = time.time()
        safe_src = PathSanitizer.validate_safe_path(source, must_exist=True)
        safe_dst = PathSanitizer.validate_safe_path(destination)

        if not safe_src.is_file():
            raise ToolExecutionError(f"Source '{safe_src}' is not a file.")

        with self.temp_manager.atomic_write(safe_dst) as swap_out:
            shutil.copy2(safe_src, swap_out)

        if not safe_dst.exists() or safe_dst.stat().st_size != safe_src.stat().st_size:
            raise VerificationError("File copy verification failed.")

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="fs_safe_copy",
            output_path=str(safe_dst),
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    def safe_move(
        self,
        source: Path,
        destination: Path,
        allow_destructive: bool = False
    ) -> ToolResult:
        """
        Moves a file to a new destination inside the sandbox.
        Requires explicit allow_destructive=True confirmation.
        """
        if not allow_destructive:
            raise PermissionDeniedError(
                f"Moving '{source.name}' is a destructive operation requiring user confirmation."
            )

        t0 = time.time()
        safe_src = PathSanitizer.validate_safe_path(source, must_exist=True)
        safe_dst = PathSanitizer.validate_safe_path(destination)

        # Atomic copy first, then recycle source
        with self.temp_manager.atomic_write(safe_dst) as swap_out:
            shutil.copy2(safe_src, swap_out)

        if not safe_dst.exists() or safe_dst.stat().st_size != safe_src.stat().st_size:
            raise VerificationError("File move staging verification failed. Source was not touched.")

        # Send original to recycle bin safely
        try:
            send2trash.send2trash(str(safe_src))
        except Exception:
            # Fallback to local quarantine
            quarantine = settings.WORKSPACE_ROOT / ".zeroo_trash"
            quarantine.mkdir(parents=True, exist_ok=True)
            shutil.move(str(safe_src), str(quarantine / safe_src.name))

        duration_ms = (time.time() - t0) * 1000
        audit_logger.log_operation(
            tool_name="fs_safe_move",
            input_count=1,
            output_count=1,
            duration_ms=duration_ms,
            success=True
        )

        return ToolResult(
            success=True,
            tool_name="fs_safe_move",
            output_path=str(safe_dst),
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    def safe_recycle(self, target: Path, allow_destructive: bool = False) -> ToolResult:
        """
        Safely recycles a file to the OS Recycle Bin instead of hard unlinking.
        Requires explicit user confirmation.
        """
        if not allow_destructive:
            raise PermissionDeniedError(
                f"Deleting '{target.name}' is a destructive operation requiring user confirmation."
            )

        t0 = time.time()
        safe_target = PathSanitizer.validate_safe_path(target, must_exist=True)

        try:
            send2trash.send2trash(str(safe_target))
        except Exception:
            # Fallback to quarantine
            quarantine = settings.WORKSPACE_ROOT / ".zeroo_trash"
            quarantine.mkdir(parents=True, exist_ok=True)
            shutil.move(str(safe_target), str(quarantine / safe_target.name))

        if safe_target.exists():
            raise VerificationError(f"Failed to recycle '{safe_target}'. File still exists at origin.")

        duration_ms = (time.time() - t0) * 1000
        audit_logger.log_operation(
            tool_name="fs_safe_recycle",
            input_count=1,
            output_count=0,
            duration_ms=duration_ms,
            success=True
        )

        return ToolResult(
            success=True,
            tool_name="fs_safe_recycle",
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    def search_files(
        self,
        dir_path: Path,
        pattern: str,
        recursive: bool = True
    ) -> ToolResult:
        """
        Recursively searches for files matching a pattern or substring inside the sandbox.
        """
        t0 = time.time()
        safe_dir = PathSanitizer.validate_safe_path(dir_path, must_exist=True)
        if not safe_dir.is_dir():
            raise ToolExecutionError(f"Target '{safe_dir}' is not a directory.")

        results = []
        glob_pat = f"**/*{pattern}*" if recursive else f"*{pattern}*"
        for p in safe_dir.glob(glob_pat):
            if p.is_file() and not p.name.startswith("."):
                stat = p.stat()
                results.append({
                    "name": p.name,
                    "path": str(p.resolve()),
                    "size_bytes": stat.st_size,
                    "mtime": stat.st_mtime,
                    "extension": p.suffix.lower()
                })

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="fs_search_files",
            data={"matches": results, "count": len(results)},
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "matches_found": len(results)}
        )

    def inspect_file(self, file_path: Path) -> ToolResult:
        """
        Inspects file metadata, checksum, and PDF attributes if applicable.
        """
        import hashlib
        t0 = time.time()
        safe_path = PathSanitizer.validate_safe_path(file_path, must_exist=True)
        if not safe_path.is_file():
            raise ToolExecutionError(f"'{safe_path}' is not a file.")

        stat = safe_path.stat()
        hasher = hashlib.sha256()
        with open(safe_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)

        info: Dict[str, Any] = {
            "name": safe_path.name,
            "path": str(safe_path.resolve()),
            "size_bytes": stat.st_size,
            "mtime": stat.st_mtime,
            "extension": safe_path.suffix.lower(),
            "sha256": hasher.hexdigest(),
            "is_pdf": safe_path.suffix.lower() == ".pdf"
        }

        if info["is_pdf"]:
            try:
                import fitz
                doc = fitz.open(str(safe_path))
                info["page_count"] = len(doc)
                info["is_encrypted"] = doc.is_encrypted
                info["metadata"] = doc.metadata or {}
                if len(doc) > 0:
                    rect = doc[0].rect
                    info["first_page_dimensions"] = {"width": rect.width, "height": rect.height}
                doc.close()
            except Exception:
                info["pdf_corrupt"] = True

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="fs_inspect_file",
            data=info,
            verification_passed=True,
            metrics={"duration_ms": duration_ms}
        )

    def create_directory(self, dir_path: Path) -> ToolResult:
        """
        Creates a new directory within the allowed sandbox.
        """
        t0 = time.time()
        safe_dir = PathSanitizer.validate_safe_path(dir_path)
        safe_dir.mkdir(parents=True, exist_ok=True)
        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="fs_create_dir",
            output_path=str(safe_dir),
            verification_passed=safe_dir.exists(),
            metrics={"duration_ms": duration_ms}
        )

    def rename_file(
        self,
        source: Path,
        new_name: str,
        allow_destructive: bool = False
    ) -> ToolResult:
        """
        Safely renames a file within its parent directory.
        """
        if not allow_destructive:
            raise PermissionDeniedError(
                f"Renaming '{source.name}' is a destructive modification requiring confirmation."
            )

        t0 = time.time()
        safe_src = PathSanitizer.validate_safe_path(source, must_exist=True)
        clean_name = PathSanitizer.sanitize_filename(new_name)
        safe_dst = safe_src.parent / clean_name

        if safe_dst.exists() and safe_dst != safe_src:
            raise ToolExecutionError(f"Target '{clean_name}' already exists.")

        os.replace(safe_src, safe_dst)
        duration_ms = (time.time() - t0) * 1000

        return ToolResult(
            success=True,
            tool_name="fs_rename_file",
            output_path=str(safe_dst),
            verification_passed=safe_dst.exists(),
            metrics={"duration_ms": duration_ms}
        )

fs_engine = FileSystemEngine()
