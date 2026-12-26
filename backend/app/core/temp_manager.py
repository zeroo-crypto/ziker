"""
ZEROo Local Document Agent — Temporary File & Atomic Write Lifecycle Manager
"""

import os
import shutil
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional
from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError

def free_path(path: Path) -> Path:
    """The path itself, or the next name that nothing uses yet: merged.pdf, merged_2.pdf, merged_3.pdf."""
    candidate, number = path, 2
    while candidate.exists():
        candidate = path.with_name(f"{path.stem}_{number}{path.suffix}")
        number += 1
    return candidate


class TempFileManager:
    """
    Manages isolated temporary files and guarantees atomic operations.
    """

    def __init__(self, session_id: Optional[str] = None, base_dir: Optional[Path] = None):
        self.session_id = session_id or uuid.uuid4().hex[:12]
        self._base_dir = base_dir
        self._cleaned = False

    @property
    def temp_dir(self) -> Path:
        root = self._base_dir or settings.temp_dir_path
        session_path = root / f"session_{self.session_id}"
        if not self._cleaned and not session_path.exists():
            session_path.mkdir(parents=True, exist_ok=True)
        return session_path

    def create_temp_file(self, suffix: str = ".tmp", prefix: str = "zeroo_") -> Path:
        """
        Creates a new empty temp file in the isolated session folder.
        """
        if self._cleaned:
            raise RuntimeError("Cannot create temp file in a cleaned TempFileManager session.")
        filename = f"{prefix}{uuid.uuid4().hex[:8]}{suffix}"
        temp_file = self.temp_dir / filename
        temp_file.touch()
        return temp_file

    @contextmanager
    def atomic_write(self, target_path: Path) -> Generator[Path, None, None]:
        """
        Context manager providing an atomic file write guarantee.
        Writes to a temporary swap file first. Only when the context exits cleanly
        is the file atomically replaced. On error, the swap file is removed.
        """
        target_dir = target_path.parent
        target_dir.mkdir(parents=True, exist_ok=True)
        
        swap_path = target_dir / f".tmp_{uuid.uuid4().hex[:8]}_{target_path.name}"
        try:
            yield swap_path
            if swap_path.exists():
                # On Windows, os.replace provides atomic overwrite if on the same filesystem.
                # Handle possible WinError 32 if file is locked by external viewers.
                replaced = False
                last_err = None
                for attempt in range(3):
                    try:
                        os.replace(swap_path, target_path)
                        replaced = True
                        break
                    except PermissionError as pe:
                        last_err = pe
                        time.sleep(0.08 * (attempt + 1))
                if not replaced and last_err:
                    raise ToolExecutionError(
                        f"'{target_path.name}' is used by another program.", "FILE_IN_USE", file=target_path.name
                    )
        except Exception:
            if swap_path.exists():
                try:
                    swap_path.unlink()
                except OSError:
                    pass
            raise

    def cleanup(self) -> None:
        """
        Safely purges the isolated session temporary directory.
        """
        self._cleaned = True
        root = self._base_dir or settings.temp_dir_path
        session_path = root / f"session_{self.session_id}"
        if session_path.exists():
            try:
                shutil.rmtree(session_path, ignore_errors=True)
            except Exception:
                pass

    @staticmethod
    def remove_stale(root: Path, older_than_hours: float = 24) -> None:
        """Deletes working folders left behind by a run that ended unexpectedly (R11)."""
        limit = time.time() - older_than_hours * 3600
        for pattern in ("session_*", "results_*"):
            for folder in root.glob(pattern):
                if folder.is_dir() and folder.stat().st_mtime < limit:
                    shutil.rmtree(folder, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
