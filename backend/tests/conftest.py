"""
Shared test fixtures: keeps every test run out of the application's real data.
"""

import pytest

from backend.app.core.config import settings
from backend.app.privacy.audit_logger import audit_logger


@pytest.fixture(autouse=True)
def isolate_app_data(tmp_path, monkeypatch):
    """
    Redirects the shared audit log and the temporary folder to tmp_path.

    The engines share one `audit_logger` whose path is fixed at import time, so the
    instance itself is patched. The temp folder is read from `settings` on every use.
    """
    app_data = tmp_path / "app_data"
    monkeypatch.setattr(audit_logger, "log_file", app_data / "audit.jsonl")
    monkeypatch.setattr(settings, "CUSTOM_TEMP_DIR", app_data / "tmp")
