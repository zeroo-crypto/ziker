"""
Shared test fixtures: keeps every test run out of the application's real data.
"""

import pytest

from backend.app.core.config import settings
from backend.app.privacy.audit_logger import audit_logger


@pytest.fixture(autouse=True)
def isolate_app_data(tmp_path, monkeypatch):
    """
    Redirects the shared audit log, the temporary folder and the current folder to tmp_path.

    The engines share one `audit_logger` whose path is fixed at import time, so the
    instance itself is patched. The temp folder is read from `settings` on every use.
    The agent resolves "." from the current folder, so without the last line a test could
    change files in the project folder.
    """
    app_data = tmp_path / "app_data"
    monkeypatch.setattr(audit_logger, "log_file", app_data / "audit.jsonl")
    monkeypatch.setattr(settings, "CUSTOM_TEMP_DIR", app_data / "tmp")
    monkeypatch.chdir(tmp_path)
