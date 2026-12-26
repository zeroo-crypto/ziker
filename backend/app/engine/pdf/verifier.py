"""
ZEROo Local Document Agent — PDF Deterministic Verifier
"""

import os
from pathlib import Path
from typing import Dict, List, Tuple
import pymupdf
from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.engine.pdf.lock import one_at_a_time

class PDFVerifier:
    """
    Independent deterministic verifier for PDF transformations.
    """

    @classmethod
    @one_at_a_time
    def verify_readable(cls, pdf_path: Path) -> Tuple[bool, int]:
        """
        Verifies that a PDF file exists, has valid header, and can be parsed by PyMuPDF.
        Returns: (is_readable, page_count)
        """
        if not pdf_path.exists() or pdf_path.stat().st_size == 0:
            return False, 0

        # Check PDF magic bytes (%PDF- within the first 1024 bytes per ISO 32000-1)
        try:
            with open(pdf_path, "rb") as f:
                header = f.read(1024)
                if b"%PDF-" not in header:
                    return False, 0
        except Exception:
            return False, 0

        try:
            doc = pymupdf.open(str(pdf_path))
            page_count = len(doc)
            needs_pass = bool(doc.needs_pass)
            doc.close()
            return (not needs_pass and page_count > 0), page_count
        except Exception:
            return False, 0

    @classmethod
    @one_at_a_time
    def require_readable(cls, pdf_path: Path) -> int:
        """Returns the page count of a PDF that can be processed, or raises an error that says why it cannot."""
        readable, page_count = cls.verify_readable(pdf_path)
        if readable:
            return page_count
        try:
            with pymupdf.open(str(pdf_path), filetype="pdf") as doc:
                locked = bool(doc.needs_pass)
        except Exception:
            locked = False
        raise ToolExecutionError(
            f"'{pdf_path.name}' is {'locked' if locked else 'unreadable'}.",
            "PDF_LOCKED" if locked else "PDF_UNREADABLE", file=pdf_path.name
        )

    @classmethod
    def verify_merge(cls, input_paths: List[Path], output_path: Path) -> bool:
        """
        Invariants:
        1. Output file exists and is valid readable PDF.
        2. Output page count == sum of input page counts.
        """
        total_input_pages = 0
        for p in input_paths:
            readable, count = cls.verify_readable(p)
            if not readable:
                raise VerificationError(f"Input PDF '{p.name}' is corrupt or unreadable.")
            total_input_pages += count

        readable, out_count = cls.verify_readable(output_path)
        if not readable:
            raise VerificationError(f"Merged output '{output_path.name}' is unreadable or corrupt.")

        if out_count != total_input_pages:
            raise VerificationError(
                f"Page count mismatch in merge: expected {total_input_pages}, got {out_count}."
            )
        return True

    @classmethod
    def verify_compress(cls, input_path: Path, output_path: Path) -> Tuple[bool, Dict[str, float]]:
        """
        Invariants:
        1. Output exists and is readable.
        2. Page count is preserved.
        """
        readable_in, in_pages = cls.verify_readable(input_path)
        readable_out, out_pages = cls.verify_readable(output_path)

        if not readable_out:
            raise VerificationError(f"Compressed output '{output_path.name}' is corrupt.")

        if in_pages != out_pages:
            raise VerificationError(
                f"Compression altered page count! Expected {in_pages}, got {out_pages}."
            )

        orig_size = input_path.stat().st_size
        new_size = output_path.stat().st_size
        bytes_saved = orig_size - new_size
        ratio = (new_size / orig_size) if orig_size > 0 else 1.0

        metrics = {
            "original_bytes": float(orig_size),
            "compressed_bytes": float(new_size),
            "bytes_saved": float(bytes_saved),
            "compression_ratio": round(ratio, 4)
        }
        return True, metrics

    @classmethod
    def verify_page_count(cls, pdf_path: Path, expected_count: int) -> bool:
        readable, count = cls.verify_readable(pdf_path)
        if not readable:
            raise VerificationError(f"PDF '{pdf_path.name}' is unreadable.")
        if count != expected_count:
            raise VerificationError(
                f"Page count mismatch: expected {expected_count}, got {count}."
            )
        return True
