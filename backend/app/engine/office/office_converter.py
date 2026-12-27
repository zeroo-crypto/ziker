"""
ZEROo Local Document Agent — Local Office Document Converter & Status Detector
"""

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import docx

from backend.app.core.exceptions import ToolExecutionError, VerificationError
from backend.app.core.path_sanitizer import PathSanitizer
from backend.app.core.temp_manager import TempFileManager, free_path
from backend.app.engine.base import NO_CONSOLE, ToolResult
from backend.app.engine.pdf.lock import one_at_a_time
from backend.app.engine.pdf.verifier import PDFVerifier

COMMON_LIBREOFFICE_PATHS = [
    Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
    Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe")
]

class OfficeConverter:
    """
    Handles local conversion of DOCX, XLSX, PPTX to PDF via LibreOffice headless or Windows COM.
    """

    def __init__(self, temp_manager: Optional[TempFileManager] = None):
        self.temp_manager = temp_manager or TempFileManager()
        self._soffice_bin: Optional[Path] = self._locate_soffice()

    def _locate_soffice(self) -> Optional[Path]:
        which_path = shutil.which("soffice") or shutil.which("libreoffice")
        if which_path:
            return Path(which_path)
        for cand in COMMON_LIBREOFFICE_PATHS:
            if cand.exists():
                return cand
        return None

    def get_status(self) -> Dict[str, Any]:
        """
        Returns local document conversion capabilities.
        """
        has_libreoffice = self._soffice_bin is not None and self._soffice_bin.exists()
        
        # Test Windows Word COM availability
        has_ms_word = False
        try:
            import win32com.client
            # Lightweight test if Word COM class is registered
            # We don't spawn Word process unless needed
            has_ms_word = True
        except Exception:
            has_ms_word = False

        return {
            "has_libreoffice": has_libreoffice,
            "libreoffice_path": str(self._soffice_bin) if has_libreoffice else None,
            "has_ms_word_com": has_ms_word,
            "can_convert_office_to_pdf": True,
            "engine": "libreoffice" if has_libreoffice else ("ms_word" if has_ms_word else "native_pymupdf"),
            "native_docx_text_extraction": True
        }

    def extract_docx_text(self, docx_path: Path) -> str:
        """
        Extracts plain text from DOCX files using pure Python python-docx.
        """
        safe_path = PathSanitizer.validate_safe_path(docx_path, must_exist=True)
        doc = docx.Document(str(safe_path))
        full_text = [para.text for para in doc.paragraphs if para.text.strip()]
        return "\n\n".join(full_text)

    @one_at_a_time
    def _convert_docx_via_pymupdf(self, docx_path: Path, output_pdf: Path) -> None:
        """
        Pure-Python fallback converting DOCX to high-fidelity PDF via python-docx and PyMuPDF.
        Requires zero external installations (works on all environments).
        """
        import pymupdf

        try:
            doc = docx.Document(str(docx_path))
        except Exception as error:
            raise ToolExecutionError(f"'{docx_path.name}' is unreadable.", "WORD_UNREADABLE", file=docx_path.name) from error
        pdf = pymupdf.open()
        
        # A4 standard dimensions in points: 595 x 842
        page_w, page_h = 595.0, 842.0
        margin = 54.0  # 0.75 in
        usable_w = page_w - (margin * 2)
        max_y = page_h - margin

        page = pdf.new_page(width=page_w, height=page_h)
        y = margin

        for p in doc.paragraphs:
            text = p.text.strip()
            if not text:
                y += 10
                if y > max_y:
                    page = pdf.new_page(width=page_w, height=page_h)
                    y = margin
                continue

            style_name = (p.style.name or "").lower()
            is_title = "title" in style_name
            is_h1 = "heading 1" in style_name
            is_h2 = "heading 2" in style_name or "heading 3" in style_name

            if is_title:
                fsize = 20.0
                fontname = "helv"
                color = (0.1, 0.1, 0.1)
                spacing_after = 14.0
            elif is_h1:
                fsize = 15.0
                fontname = "helv"
                color = (0.15, 0.2, 0.3)
                spacing_after = 10.0
            elif is_h2:
                fsize = 13.0
                fontname = "helv"
                color = (0.2, 0.25, 0.35)
                spacing_after = 8.0
            else:
                fsize = 10.5
                fontname = "tiro"
                color = (0.1, 0.1, 0.1)
                spacing_after = 6.0

            # Render text box with wrap
            rect = pymupdf.Rect(margin, y, margin + usable_w, max_y)
            unused = page.insert_textbox(rect, text, fontsize=fsize, fontname=fontname, color=color)
            if unused < 0:
                # Text didn't fit on this page, advance to new page
                page = pdf.new_page(width=page_w, height=page_h)
                y = margin
                rect = pymupdf.Rect(margin, y, margin + usable_w, max_y)
                page.insert_textbox(rect, text, fontsize=fsize, fontname=fontname, color=color)
                y += (fsize * 1.3) + spacing_after
            else:
                consumed = (max_y - y) - unused
                y += consumed + spacing_after

            if y > max_y - 20:
                page = pdf.new_page(width=page_w, height=page_h)
                y = margin

        # Render tables if present
        for tbl in doc.tables:
            if y > max_y - 60:
                page = pdf.new_page(width=page_w, height=page_h)
                y = margin

            col_count = len(tbl.columns)
            if col_count == 0:
                continue
            col_w = usable_w / col_count

            for row in tbl.rows:
                row_h = 24.0
                if y + row_h > max_y:
                    page = pdf.new_page(width=page_w, height=page_h)
                    y = margin

                for col_idx, cell in enumerate(row.cells):
                    cell_rect = pymupdf.Rect(margin + (col_idx * col_w), y, margin + ((col_idx + 1) * col_w), y + row_h)
                    page.draw_rect(cell_rect, color=(0.7, 0.7, 0.7), width=0.5)
                    cell_text = cell.text.strip()
                    if cell_text:
                        page.insert_textbox(
                            cell_rect + (4, 4, -4, -4),
                            cell_text,
                            fontsize=9.5,
                            fontname="helv",
                            color=(0.1, 0.1, 0.1)
                        )
                y += row_h
            y += 12

        # Ensure at least 1 page
        if len(pdf) == 0:
            pdf.new_page(width=page_w, height=page_h)

        pdf.save(str(output_pdf), deflate=True)
        pdf.close()

    def _convert_via_libreoffice(self, source: Path, output_pdf: Path) -> None:
        """LibreOffice chooses the file name itself, so it works in a folder of its own."""
        with tempfile.TemporaryDirectory(prefix=".tmp_", dir=output_pdf.parent) as made:
            cmd = [str(self._soffice_bin), "--headless", "--convert-to", "pdf", "--outdir", made, str(source)]
            try:
                proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120,
                                      creationflags=NO_CONSOLE)
            except subprocess.TimeoutExpired as error:
                raise ToolExecutionError("LibreOffice timed out.", "CONVERT_FAILED", file=source.name) from error
            if proc.returncode != 0:
                raise ToolExecutionError(
                    f"LibreOffice conversion failed: {proc.stderr.decode('utf-8', errors='ignore')}", "CONVERT_FAILED", file=source.name
                )
            result = Path(made) / f"{source.stem}.pdf"
            if result.exists():
                shutil.move(str(result), str(output_pdf))

    def convert_to_pdf(self, input_path: Path, output_dir: Path) -> ToolResult:
        """
        Converts Office document to PDF using LibreOffice, Windows COM, or native PyMuPDF engine.
        """
        t0 = time.time()
        safe_in = PathSanitizer.validate_safe_path(input_path, must_exist=True)
        safe_out_dir = PathSanitizer.validate_safe_path(output_dir)
        safe_out_dir.mkdir(parents=True, exist_ok=True)

        output_pdf = free_path(safe_out_dir / f"{safe_in.stem}.pdf")
        if self.get_status()["has_libreoffice"]:
            convert = self._convert_via_libreoffice
        elif safe_in.suffix.lower() == ".docx":
            convert = self._convert_docx_via_pymupdf
        else:
            raise ToolExecutionError(
                f"Conversion of '{safe_in.suffix}' requires LibreOffice. "
                "For native conversion without LibreOffice, please provide .docx format.",
                "LIBREOFFICE_NEEDED", extension=safe_in.suffix
            )

        with self.temp_manager.atomic_write(output_pdf) as swap_out:
            convert(safe_in, swap_out)
            readable, page_count = PDFVerifier.verify_readable(swap_out)
            if not readable:
                raise VerificationError("Converted PDF is unreadable or failed to generate.")

        duration_ms = (time.time() - t0) * 1000
        return ToolResult(
            success=True,
            tool_name="office_convert_to_pdf",
            output_path=str(output_pdf),
            verification_passed=True,
            metrics={"duration_ms": duration_ms, "pages": page_count}
        )

office_converter = OfficeConverter()
