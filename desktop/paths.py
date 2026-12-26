"""
ZEROo PDF Agent — Location and small settings file of the desktop application
"""

import json
import os
from pathlib import Path
from typing import Any, Dict


def data_dir() -> Path:
    """Application data folder. PDF_AGENT_DATA_DIR replaces it during tests."""
    override = os.environ.get("PDF_AGENT_DATA_DIR")
    path = Path(override) if override else Path(os.environ["LOCALAPPDATA"]) / "ZEROo" / "PDFAgent"
    path.mkdir(parents=True, exist_ok=True)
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
