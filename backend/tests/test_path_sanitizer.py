"""
Unit tests for PathSanitizer & Sandbox Security Guard
"""

import pytest
from pathlib import Path
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.exceptions import PathSecurityViolation

def test_sanitize_filename_normal():
    assert PathSanitizer.sanitize_filename("my_document.pdf") == "my_document.pdf"
    assert PathSanitizer.sanitize_filename("  spaces_document.pdf  ") == "spaces_document.pdf"

def test_sanitize_filename_illegal_chars():
    dirty = 'test<file>:name*"with?/illegal|chars.pdf'
    cleaned = PathSanitizer.sanitize_filename(dirty)
    for bad_char in '<>:"/\\|?*':
        assert bad_char not in cleaned
    assert cleaned.endswith(".pdf")

def test_sanitize_filename_windows_reserved():
    assert PathSanitizer.sanitize_filename("CON.pdf") == "safe_CON.pdf"
    assert PathSanitizer.sanitize_filename("nul.txt") == "safe_nul.txt"
    assert PathSanitizer.sanitize_filename("aux.pdf") == "safe_aux.pdf"

def test_sanitize_filename_empty():
    assert PathSanitizer.sanitize_filename("") == "unnamed_document"
    assert PathSanitizer.sanitize_filename("   ") == "unnamed_document"

def test_validate_safe_path_valid(tmp_path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    target = sandbox / "file.pdf"
    target.touch()

    safe_path = PathSanitizer.validate_safe_path(target, allowed_roots=[sandbox], must_exist=True)
    assert safe_path == target.resolve()

def test_validate_safe_path_traversal_blocked(tmp_path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    secret = tmp_path / "secret.txt"
    secret.touch()

    # Try path traversal escaping sandbox
    traversal_path = sandbox / ".." / "secret.txt"
    with pytest.raises(PathSecurityViolation, match="Path traversal blocked"):
        PathSanitizer.validate_safe_path(traversal_path, allowed_roots=[sandbox])

def test_validate_safe_path_alternate_data_stream(tmp_path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    ads_path = str(sandbox / "doc.pdf") + ":hidden_stream"
    with pytest.raises(PathSecurityViolation, match="Alternate Data Stream"):
        PathSanitizer.validate_safe_path(ads_path, allowed_roots=[sandbox])

def test_validate_safe_path_null_byte(tmp_path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    null_byte_path = str(sandbox / "doc.pdf\x00.exe")
    with pytest.raises(PathSecurityViolation, match="Null byte injection"):
        PathSanitizer.validate_safe_path(null_byte_path, allowed_roots=[sandbox])

def test_validate_safe_path_reserved_name(tmp_path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    bad_device_path = sandbox / "CON"
    with pytest.raises(PathSecurityViolation, match="reserved Windows device name"):
        PathSanitizer.validate_safe_path(bad_device_path, allowed_roots=[sandbox])
