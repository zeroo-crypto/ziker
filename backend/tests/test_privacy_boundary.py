"""
Unit tests for Privacy Boundary & Audit Logging
"""

import json
import pytest
from pathlib import Path
from backend.app.privacy.audit_logger import AuditLogger
from backend.app.privacy.boundary import PrivacyBoundary
from backend.app.core.exceptions import PrivacyViolationError

def test_audit_logger_records_metadata_without_content(tmp_path):
    log_file = tmp_path / "test_audit.jsonl"
    logger = AuditLogger(log_file=log_file)

    logger.log_operation(
        tool_name="pdf_merge",
        input_count=3,
        output_count=1,
        duration_ms=45.2,
        success=True,
        extra_meta={"compression_ratio": 0.85}
    )

    history = logger.get_recent_history(limit=10)
    assert len(history) == 1
    record = history[0]
    assert record["tool_name"] == "pdf_merge"
    assert record["input_file_count"] == 3
    assert record["output_file_count"] == 1
    assert record["success"] is True
    # Ensure no document content or raw text field exists
    assert "document_text" not in record
    assert "content" not in record

def test_privacy_boundary_blocks_without_consent(monkeypatch):
    boundary = PrivacyBoundary()

    with pytest.raises(PrivacyViolationError, match="AIR_GAP_MODE"):
        boundary.verify_outbound_request("openai", "sample prompt", consent_token_id=None)

def test_privacy_boundary_with_valid_consent(monkeypatch):
    monkeypatch.setattr("backend.app.core.config.settings.AIR_GAP_MODE", False)
    monkeypatch.setattr("backend.app.core.config.settings.ALLOW_CLOUD_AI", True)

    boundary = PrivacyBoundary()
    payload = "Summarize this metadata"
    token_id = boundary.issue_consent_token(provider="openai", payload_preview=payload)

    assert boundary.verify_outbound_request("openai", payload, consent_token_id=token_id) is True

    # Token cannot be reused (consumed)
    with pytest.raises(PrivacyViolationError, match="consumed"):
        boundary.verify_outbound_request("openai", payload, consent_token_id=token_id)
