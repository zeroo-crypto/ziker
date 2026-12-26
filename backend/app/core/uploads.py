"""
ZEROo Local Document Agent — Uploaded Files (B1, B2)

The name sent with an upload is only shown to the user. On disk every file gets a name made by the server.
"""

import re
import shutil
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet, Iterator, Tuple

from fastapi import UploadFile

from backend.app.core.exceptions import ToolExecutionError
from backend.app.core.messages import ApiError
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager
from backend.app.privacy.audit_logger import Operation, audit_logger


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
        self.names: Dict[str, str] = {}  # name on disk -> name to show

    def save(self, file: UploadFile, allowed: FrozenSet[str]) -> SavedUpload:
        original = re.split(r"[\\/]", file.filename or "")[-1]
        name = PathSanitizer.sanitize_filename(original)
        extension = Path(name).suffix.lower()
        if extension not in allowed:
            raise ToolExecutionError(
                f"File type of '{name}' is not accepted.", "FILE_TYPE", file=name, accepted=", ".join(sorted(allowed))
            )
        path = self.output(extension)
        with open(path, "wb") as target:
            shutil.copyfileobj(file.file, target)
        self.names[path.name] = name
        return SavedUpload(path, name)

    def output(self, extension: str = "") -> Path:
        """A new path for a result, or a folder when there is no extension."""
        return self._temp.temp_dir / f"{uuid.uuid4().hex}{extension}"

    def cleanup(self) -> None:
        self._temp.cleanup()


@contextmanager
def workspace() -> Iterator[UploadWorkspace]:
    """A temporary folder. After an error it is deleted and the user gets a message; after success the caller deletes it."""
    work = UploadWorkspace()
    try:
        yield work
    except Exception as error:
        work.cleanup()
        raise ApiError(error, work.names) from error


@contextmanager
def upload_job(tool_name: str, input_count: int = 1) -> Iterator[Tuple[UploadWorkspace, Operation]]:
    """A workspace whose outcome is written to the audit log."""
    with workspace() as work, audit_logger.operation(tool_name, input_count) as operation:
        yield work, operation
