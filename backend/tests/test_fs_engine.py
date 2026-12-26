"""
Unit tests for Sandboxed FileSystem Engine (Phase 3 Gate)
"""

import pytest
from pathlib import Path
from backend.app.core.config import settings
from backend.app.core.exceptions import PermissionDeniedError, PathSecurityViolation
from backend.app.engine.filesystem.fs_engine import FileSystemEngine

@pytest.fixture
def sandbox_env(tmp_path):
    sandbox = tmp_path / "sandbox"
    sandbox.mkdir()
    settings.add_allowed_root(sandbox)

    # Populate sample files
    (sandbox / "doc1.pdf").write_bytes(b"A" * 100)
    (sandbox / "doc10.pdf").write_bytes(b"B" * 500)
    (sandbox / "doc2.pdf").write_bytes(b"C" * 200)
    (sandbox / "notes.txt").write_bytes(b"Hello world")
    (sandbox / ".hidden.pdf").write_bytes(b"Secret")

    return sandbox

def test_fs_list_directory(sandbox_env):
    engine = FileSystemEngine()
    result = engine.list_directory(sandbox_env)

    assert result.success is True
    files = result.data["files"]
    names = [f["name"] for f in files]
    assert "doc1.pdf" in names
    assert "doc2.pdf" in names
    assert "doc10.pdf" in names
    assert "notes.txt" in names
    assert ".hidden.pdf" not in names  # Hidden files skipped

def test_fs_filter_files(sandbox_env):
    engine = FileSystemEngine()
    res = engine.list_directory(sandbox_env)
    files = res.data["files"]

    # Filter only PDFs
    pdf_files = engine.filter_files(files, extensions=[".pdf"])
    assert len(pdf_files) == 3

    # Filter by min size > 150 bytes
    large_files = engine.filter_files(files, min_size_bytes=150)
    large_names = [f["name"] for f in large_files]
    assert "doc1.pdf" not in large_names
    assert "doc2.pdf" in large_names
    assert "doc10.pdf" in large_names

def test_fs_natural_sort(sandbox_env):
    engine = FileSystemEngine()
    res = engine.list_directory(sandbox_env)
    pdf_files = engine.filter_files(res.data["files"], extensions=[".pdf"])

    sorted_files = engine.sort_files(pdf_files, by="name", descending=False)
    sorted_names = [f["name"] for f in sorted_files]
    # Natural sort order: doc1, doc2, doc10 (not alphabetical doc1, doc10, doc2)
    assert sorted_names == ["doc1.pdf", "doc2.pdf", "doc10.pdf"]

def test_fs_safe_copy(sandbox_env):
    engine = FileSystemEngine()
    src = sandbox_env / "doc1.pdf"
    dst = sandbox_env / "doc1_copy.pdf"

    result = engine.safe_copy(src, dst)
    assert result.success is True
    assert dst.exists()
    assert dst.stat().st_size == src.stat().st_size

def test_fs_safe_move_permission_gate(sandbox_env):
    engine = FileSystemEngine()
    src = sandbox_env / "doc1.pdf"
    dst = sandbox_env / "moved_doc1.pdf"

    # Must raise PermissionDeniedError if not explicitly approved
    with pytest.raises(PermissionDeniedError, match="destructive operation"):
        engine.safe_move(src, dst, allow_destructive=False)

def test_fs_safe_move_approved(sandbox_env):
    engine = FileSystemEngine()
    src = sandbox_env / "doc2.pdf"
    dst = sandbox_env / "moved_doc2.pdf"

    result = engine.safe_move(src, dst, allow_destructive=True)
    assert result.success is True
    assert dst.exists()
    assert not src.exists()
