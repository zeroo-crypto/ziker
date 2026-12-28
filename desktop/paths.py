"""
ZIKer — Location and small settings file of the desktop application
"""

import functools
import json
import os
from pathlib import Path
from typing import Any, Dict


def data_dir() -> Path:
    """Application data folder. PDF_AGENT_DATA_DIR replaces it during tests."""
    override = os.environ.get("PDF_AGENT_DATA_DIR")
    path = Path(override) if override else _named_folder(Path(os.environ["LOCALAPPDATA"]))
    path.mkdir(parents=True, exist_ok=True)
    return path


@functools.cache
def _named_folder(root: Path) -> Path:
    """
    The folder is called ZIKer. Until version 0.1.0 the application was called ZEROo PDF Agent, so its
    folder is renamed at the first start. While the old application is open that fails, and this session
    keeps using the old folder. The answer is remembered, so it cannot change while the application runs.
    """
    path, before = root / "ZIKer", root / "ZEROo" / "PDFAgent"
    if path.exists() or not before.is_dir():
        return path
    try:
        before.rename(path)
    except OSError:
        return before
    try:
        before.parent.rmdir()  # only when nothing else is in it
    except OSError:
        pass
    return path


def _settings_file() -> Path:
    return data_dir() / "settings.json"


def load_settings() -> Dict[str, Any]:
    """Returns the saved settings, or an empty dict when the file is missing or damaged."""
    try:
        data = json.loads(_settings_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_settings(values: Dict[str, Any]) -> None:
    """Merges `values` into the settings file with an atomic replace."""
    target = _settings_file()
    swap = target.with_suffix(".tmp")
    swap.write_text(json.dumps({**load_settings(), **values}, indent=2), encoding="utf-8")
    os.replace(swap, target)
