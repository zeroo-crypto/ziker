"""
ZEROo Local Document Agent — Path Sanitizer & Sandbox Security Guard
"""

import os
import re
from pathlib import Path
from typing import List, Optional
from backend.app.core.config import settings
from backend.app.core.exceptions import PathSecurityViolation

# Windows reserved device names
RESERVED_DEVICE_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
}

# Illegal characters in Windows filenames
ILLEGAL_CHARS_PATTERN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

class PathSanitizer:
    """
    Enforces filesystem sandboxing and security invariants across all file operations.
    """

    @classmethod
    def sanitize_filename(cls, filename: str, fallback: str = "unnamed_document") -> str:
        """
        Sanitizes a filename by stripping control characters and illegal OS symbols.
        """
        if not filename or not filename.strip():
            return fallback

        # Strip null bytes and illegal characters
        clean_name = ILLEGAL_CHARS_PATTERN.sub("_", filename.strip())
        
        # Check stem against Windows reserved device names
        stem = Path(clean_name).stem.upper()
        if stem in RESERVED_DEVICE_NAMES:
            clean_name = f"safe_{clean_name}"

        # Prevent leading/trailing dots and spaces
        clean_name = clean_name.strip(" .")
        return clean_name if clean_name else fallback

    @classmethod
    def validate_safe_path(
        cls,
        target_path: str | Path,
        allowed_roots: Optional[List[Path]] = None,
        must_exist: bool = False
    ) -> Path:
        """
        Resolves canonical path and validates it resides strictly inside an allowed root.
        
        Raises:
            PathSecurityViolation if path escapes sandbox or uses illegal patterns.
        """
        if not target_path:
            raise PathSecurityViolation("Path cannot be empty.")

        path_str = str(target_path)

        # Detect Windows Alternate Data Streams (e.g. file.pdf:hidden)
        # Note: on Windows drive letter 'C:' has a colon at index 1, so check colons beyond index 1
        drive, rest = os.path.splitdrive(path_str)
        if ":" in rest:
            raise PathSecurityViolation(f"Illegal Alternate Data Stream detected in path: '{path_str}'")

        # Null byte injection check
        if "\x00" in path_str:
            raise PathSecurityViolation("Null byte injection detected in path.")

        # Resolve canonical path
        try:
            resolved_path = Path(path_str).resolve()
        except Exception as e:
            raise PathSecurityViolation(f"Failed to resolve path '{path_str}': {e}")

        # Check existence if required
        if must_exist and not resolved_path.exists():
            raise PathSecurityViolation(
                f"Target path does not exist: '{resolved_path}'", "FILE_MISSING", file=resolved_path.name
            )

        # Boundary check
        roots = allowed_roots or settings.ALLOWED_ROOTS
        is_inside_allowed = False
        for root in roots:
            resolved_root = Path(root).resolve()
            try:
                # relative_to will succeed if resolved_path is inside or equal to resolved_root
                resolved_path.relative_to(resolved_root)
                is_inside_allowed = True
                break
            except ValueError:
                continue

        if not is_inside_allowed:
            raise PathSecurityViolation(
                f"Path traversal blocked: '{resolved_path}' is outside designated allowed roots."
            )

        # Check path segments for reserved device names
        for part in resolved_path.parts:
            part_stem = Path(part).stem.upper()
            if part_stem in RESERVED_DEVICE_NAMES:
                raise PathSecurityViolation(f"Path contains reserved Windows device name: '{part}'")

        return resolved_path
