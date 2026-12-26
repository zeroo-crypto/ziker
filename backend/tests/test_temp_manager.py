"""
Unit tests for TempFileManager & Atomic Writes
"""

import pytest
from pathlib import Path
from backend.app.core.temp_manager import TempFileManager

def test_temp_file_creation(tmp_path):
    with TempFileManager(base_dir=tmp_path) as mgr:
        temp_file = mgr.create_temp_file(suffix=".pdf")
        assert temp_file.exists()
        assert temp_file.name.endswith(".pdf")
        assert mgr.temp_dir.exists()
        assert mgr.temp_dir.parent == tmp_path

    # After context exit, session temp_dir should be purged
    assert not mgr.temp_dir.exists()

def test_atomic_write_success(tmp_path):
    target = tmp_path / "final_document.txt"
    mgr = TempFileManager()

    with mgr.atomic_write(target) as swap:
        assert swap.parent == target.parent
        with open(swap, "w", encoding="utf-8") as f:
            f.write("Deterministic verified content")

    # Target should exist with expected content, swap should be gone
    assert target.exists()
    assert target.read_text(encoding="utf-8") == "Deterministic verified content"

def test_atomic_write_rollback_on_failure(tmp_path):
    target = tmp_path / "corrupt_document.txt"
    target.write_text("Original pristine content", encoding="utf-8")
    mgr = TempFileManager()

    with pytest.raises(RuntimeError, match="Simulated crash"):
        with mgr.atomic_write(target) as swap:
            with open(swap, "w", encoding="utf-8") as f:
                f.write("Corrupted partial content")
            raise RuntimeError("Simulated crash")

    # Original target should remain untouched
    assert target.read_text(encoding="utf-8") == "Original pristine content"
    # No dangling .tmp files in directory
    assert list(tmp_path.glob(".tmp_*")) == []
