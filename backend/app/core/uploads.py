"""
ZEROo Local Document Agent — Uploaded Files (B1, B2)

The name sent with an upload is only shown to the user. On disk every file gets a name made by the server.
"""

import re
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet

from fastapi import UploadFile

from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager


@dataclass(frozen=True)
class SavedUpload:
    path: Path  # server-made name
    name: str   # the user's name, for display and download only

    @property
    def stem(self) -> str:
        return Path(self.name).stem

    def part_name(self, part: Path) -> str:
        """Name for a file the engine derived from `path`, e.g. '<stem>_part1.pdf'."""
        return self.stem + part.name.removeprefix(self.path.stem)


class UploadWorkspace:
    """The temporary folder of one request."""

    def __init__(self):
        self._temp = TempFileManager()
        self._names: Dict[str, str] = {}

    def save(self, file: UploadFile, allowed: FrozenSet[str]) -> SavedUpload:
        original = re.split(r"[\\/]", file.filename or "")[-1]
        name = PathSanitizer.sanitize_filename(original)
        extension = Path(name).suffix.lower()
        if extension not in allowed:
            accepted = ", ".join(sorted(allowed))
            raise ToolExecutionError(f"Jenis berkas '{name}' tidak diterima di sini. Pilih berkas {accepted}.")
        path = self.output(extension)
        with open(path, "wb") as target:
            shutil.copyfileobj(file.file, target)
        self._names[path.name] = name
        return SavedUpload(path, name)

    def output(self, extension: str = "") -> Path:
        """A new path for a result, or a folder when there is no extension."""
        return self._temp.temp_dir / f"{uuid.uuid4().hex}{extension}"

    def explain(self, error: Exception) -> str:
        """The error text with the user's file names in place of the server's."""
        text = str(error)
        for stored, name in self._names.items():
            text = text.replace(stored, name)
        return text

    def cleanup(self) -> None:
        self._temp.cleanup()
