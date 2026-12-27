"""
ZEROo Local Document Agent — Local Optical Character Recognition (OCR) Engine
"""

import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np
from PIL import Image
import pymupdf

from backend.app.core.config import settings
from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager
from backend.app.engine.base import NO_CONSOLE, ToolResult
from backend.app.engine.pdf.lock import pdf_lock
from backend.app.engine.pdf.verifier import PDFVerifier

COMMON_TESSERACT_PATHS = [
    Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
    Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe"
]

class OCREngine:
    """
    Local privacy-first OCR engine with image preprocessing and searchable PDF generation.
    """

    def __init__(self, temp_manager: Optional[TempFileManager] = None):
        self.temp_manager = temp_manager or TempFileManager()
        self._tesseract_bin: Optional[Path] = self._locate_tesseract()

    def _locate_tesseract(self) -> Optional[Path]:
        which_path = shutil.which("tesseract")
        if which_path:
            return Path(which_path)
        for cand in COMMON_TESSERACT_PATHS:
            if cand.exists():
                return cand
        return None

    def is_ocr_available(self) -> bool:
        """Returns True if local Tesseract OCR binary is located."""
        return self._tesseract_bin is not None and self._tesseract_bin.exists()

    def preprocess_image(self, image_path: Path, output_path: Path) -> Path:
        """
        Preprocesses image for OCR: converts to grayscale, applies bilateral filter, and Otsu binarization.
        """
        img = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
        if img is None:
            raise ToolExecutionError(f"Failed to load image for preprocessing: '{image_path.name}'")

        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Denoise preserving edges
        denoised = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Otsu's thresholding
        _, binary = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        cv2.imwrite(str(output_path), binary)
        return output_path

    def make_searchable_pdf(
        self,
        input_path: Path,
        output_path: Path,
        language: str = "eng+ind"
    ) -> ToolResult:
        """
        Generates a searchable sandwich PDF (original image + hidden selectable OCR text layer).
        If document already has native text, bypasses OCR to save resources.
        """
        t0 = time.time()
        safe_in = PathSanitizer.validate_safe_path(input_path, must_exist=True)
        safe_out = PathSanitizer.validate_safe_path(output_path)

        # 1. Native text check
        if safe_in.suffix.lower() == ".pdf":
            total_pages = PDFVerifier.require_readable(safe_in)
            with pdf_lock, pymupdf.open(str(safe_in)) as doc:
                native_text = "".join(page.get_text() for page in doc).strip()

            if len(native_text) > 30:
                # Document already has rich text stream
                shutil.copy2(safe_in, safe_out)
                duration_ms = (time.time() - t0) * 1000
                return ToolResult(
                    success=True,
                    tool_name="ocr_document",
                    output_path=str(safe_out),
                    verification_passed=True,
                    data={"method": "native_bypass", "char_count": len(native_text)},
                    metrics={"duration_ms": duration_ms, "pages": total_pages}
                )

        # 2. Check OCR engine presence
        if not self.is_ocr_available():
            raise ToolExecutionError(
                "Local Tesseract OCR engine was not found on this system. "
                "Please install Tesseract OCR from official Windows release or add to PATH.",
                "OCR_MISSING"
            )

        # 3. Process via Tesseract CLI
        with self.temp_manager.atomic_write(safe_out) as swap_out:
            # Tesseract appends .pdf automatically when target format is pdf
            tess_base_out = swap_out.with_suffix("")
            cmd = [
                str(self._tesseract_bin),
                str(safe_in),
                str(tess_base_out),
                "-l", language,
                "pdf"
            ]

            try:
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=180,
                    creationflags=NO_CONSOLE,
                    check=False
                )
                if proc.returncode != 0:
                    raise ToolExecutionError(
                        f"Tesseract OCR failed: {proc.stderr.decode('utf-8', errors='ignore')}", "OCR_FAILED", file=safe_in.name
                    )

                generated_pdf = tess_base_out.with_suffix(".pdf")
                if generated_pdf.exists() and generated_pdf != swap_out:
                    shutil.move(str(generated_pdf), str(swap_out))

            except subprocess.TimeoutExpired:
                raise ToolExecutionError("OCR processing timed out.", "OCR_TIMEOUT")

            readable, page_count = PDFVerifier.verify_readable(swap_out)
            if not readable:
                raise VerificationError("Searchable PDF generated by OCR is unreadable.")

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="ocr_document",
            output_path=str(safe_out),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "pages": page_count}
        )

ocr_engine = OCREngine()
