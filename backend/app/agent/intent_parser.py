"""
ZEROo Local Document Agent — Natural Language Intent Parser & Slot Extractor
Supports Indonesian & English intents with zero-token offline deterministic parsing.
"""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from backend.app.core.file_types import IMAGES, OFFICE

class ParsedIntent(BaseModel):
    intent_type: str = Field(..., description="Primary action category: MERGE, COMPRESS, SPLIT, ROTATE, WATERMARK, CONVERT, EXTRACT_TEXT, PIPELINE")
    source_dir: Optional[str] = None
    target_files: List[str] = Field(default_factory=list)
    output_destination: Optional[str] = None
    file_extensions: List[str] = Field(default_factory=lambda: [".pdf"])
    min_size_mb: Optional[float] = None
    max_size_mb: Optional[float] = None
    sort_by: str = "name"
    sort_descending: bool = False
    pipeline_operations: List[str] = Field(default_factory=list)
    operation_params: Dict[str, Any] = Field(default_factory=dict)
    raw_prompt: str = ""

class IntentParser:
    """
    Offline deterministic natural language intent parser.
    Extracts slots from prompts in Indonesian and English without cloud LLM calls.
    """

    @classmethod
    def parse(cls, prompt: str) -> ParsedIntent:
        p = prompt.strip()
        lower = p.lower()
        intent = ParsedIntent(intent_type="UNKNOWN", raw_prompt=p)

        # 1. Detect Size thresholds (e.g. "lebih dari 20 MB", "> 20MB", "over 20 MB", "larger than 50MB")
        size_more_match = re.search(r'(?:lebih dari|>|over|larger than|greater than)\s*(\d+(?:\.\d+)?)\s*(?:mb|megabytes?)', lower)
        if size_more_match:
            intent.min_size_mb = float(size_more_match.group(1))

        size_less_match = re.search(r'(?:kurang dari|<|under|smaller than|less than)\s*(\d+(?:\.\d+)?)\s*(?:mb|megabytes?)', lower)
        if size_less_match:
            intent.max_size_mb = float(size_less_match.group(1))

        # 2. Detect Sort criteria ("urutkan berdasarkan nama", "sort by date", "sort by filename")
        if any(term in lower for term in ["urutkan berdasarkan nama", "sort by name", "sort by filename", "urutan nama"]):
            intent.sort_by = "name"
        elif any(term in lower for term in ["urutkan berdasarkan ukuran", "sort by size"]):
            intent.sort_by = "size"
        elif any(term in lower for term in ["urutkan berdasarkan tanggal", "sort by date", "sort by mtime"]):
            intent.sort_by = "mtime"

        # 3. Detect Source and Destination Folders
        # Helper for extracting path (quoted first, then unquoted)
        def _extract_path(prefix_pattern: str, text: str) -> Optional[str]:
            m_quoted = re.search(prefix_pattern + r'\s*[\'"]([^\'"]+)[\'"]', text, re.IGNORECASE)
            if m_quoted:
                return m_quoted.group(1).strip()
            m_unquoted = re.search(prefix_pattern + r'\s+([^\s,;]+)', text, re.IGNORECASE)
            if m_unquoted:
                return m_unquoted.group(1).strip().rstrip(".,;:")
            return None

        dest_val = _extract_path(r'(?:ke folder|to folder|simpan ke|save to|output to)', p)
        if dest_val:
            intent.output_destination = dest_val

        src_val = _extract_path(r'(?:di folder|in folder|dari folder|from folder)', p)
        if src_val:
            intent.source_dir = "." if src_val.lower() in ["ini", "this", "current"] else src_val
        elif "folder ini" in lower or "this folder" in lower or "current folder" in lower:
            intent.source_dir = "."

        # 4. Detect Specific Files mentioned in quotes or ending in .pdf/.docx/.png/.jpg
        file_matches = re.findall(r'[\'"]([^\'"]+\.(?:pdf|docx|png|jpg|jpeg))[\'"]|([a-zA-Z0-9_\-]+\.(?:pdf|docx|png|jpg|jpeg))', p, re.IGNORECASE)
        explicit_files = [m[0] or m[1] for m in file_matches]
        if explicit_files:
            if dest_val:
                dest_base = Path(dest_val).name.lower()
                explicit_files = [f for f in explicit_files if Path(f).name.lower() != dest_base]
            intent.target_files = explicit_files

        # 5. Detect Watermark Text (e.g., watermark 'CONFIDENTIAL', watermark "RAHASIA")
        wm_match = re.search(r'(?:watermark|cap)\s+[\'"]([^\'"]+)[\'"]', p, re.IGNORECASE)
        if wm_match:
            intent.operation_params["watermark_text"] = wm_match.group(1)

        # 6. Detect Rotation Angle (e.g. "putar 90 derajat", "rotate 180 degrees")
        rot_match = re.search(r'(?:putar|rotate)\s*(?:sebesar)?\s*(\d+)\s*(?:derajat|degrees?)', lower)
        if rot_match:
            intent.operation_params["degrees"] = int(rot_match.group(1))

        # 7. Detect parameters for specialized operations
        # Page numbers format
        pn_fmt_match = re.search(r'format\s+[\'"]([^\'"]+)[\'"]', p, re.IGNORECASE)
        if pn_fmt_match:
            intent.operation_params["format_str"] = pn_fmt_match.group(1)

        # Numbers/pages list (e.g. "halaman 2, 4" or "pages 1, 3")
        pages_match = re.search(r'(?:halaman|pages?)\s+([0-9,\s\-]+)', p, re.IGNORECASE)
        if pages_match:
            intent.operation_params["page_specs"] = pages_match.group(1).strip()

        # Search pattern
        search_match = re.search(r'(?:cari|search|find)\s+(?:file\s+)?[\'"]([^\'"]+)[\'"]', p, re.IGNORECASE)
        if search_match:
            intent.operation_params["pattern"] = search_match.group(1)

        # New name for rename
        rename_match = re.search(r'(?:menjadi|to|as)\s+[\'"]([^\'"]+)[\'"]', p, re.IGNORECASE)
        if rename_match:
            intent.operation_params["new_name"] = rename_match.group(1)

        # 8. Classify Primary Intent & Multi-step Pipeline
        # Strip extracted paths, folder names, and quoted arguments so paths like "C:\temp\watermark" don't falsely trigger intents
        action_text = lower
        if intent.source_dir and intent.source_dir != ".":
            action_text = action_text.replace(intent.source_dir.lower(), "")
        if intent.output_destination:
            action_text = action_text.replace(intent.output_destination.lower(), "")
        for tf in intent.target_files:
            action_text = action_text.replace(tf.lower(), "")
        # Remove quoted values (e.g. watermark text 'RAHASIA' or 'laporan')
        action_text = re.sub(r'[\'"][^\'"]*[\'"]', ' ', action_text)

        action_keyword_map = {
            "merge": ["gabung", "merge", "kombinasi", "combine"],
            "compress": ["kompres", "compress", "kecilkan ukuran", "reduce size"],
            "split": ["pisah", "split", "pecah"],
            "rotate": ["putar", "rotate"],
            "watermark": ["watermark", "tanda air", "cap"],
            "page_numbers": ["nomor halaman", "page number", "page numbers", "penomoran", "page numbering", "beri nomor"],
            "extract_text": ["ekstrak teks", "extract text", "ambil teks", "baca teks", "ekstrak isi", "baca dokumen"],
            "ocr": ["ocr", "searchable", "scan to text"],
            "convert": ["ubah dokumen", "ubah file", "ke pdf", "to pdf", "konversi", "jadikan pdf", "convert"],
            "reorder": ["susun ulang", "reorder", "urutan halaman", "rearrange"],
            "delete_pages": ["hapus halaman", "delete page", "delete pages", "buang halaman"],
            "extract_pages": ["ekstrak halaman", "extract page", "extract pages", "ambil halaman"],
            "metadata": ["metadata", "properti dokumen", "pengarang", "author"],
            "pdf_to_images": ["pdf ke gambar", "pdf to image", "pdf to images", "jadikan gambar", "render gambar"],
            "images_to_pdf": ["gambar ke pdf", "images to pdf", "image to pdf", "gabung gambar ke pdf"],
            "search_files": ["cari file", "search file", "temukan file", "find files", "cari dokumen", "cari pdf"],
            "create_dir": ["buat folder", "buat direktori", "create folder", "make folder", "mkdir"],
            "rename_file": ["ganti nama", "rename", "ubah nama file"],
            "safe_recycle": ["buang ke tempat sampah", "recycle", "hapus file", "delete file", "hapus semua", "hapus dokumen", "hapus"],
            "move_file": ["pindahkan", "pindah", "geser", "move"],
            "copy_file": ["salin", "copy", "duplikat", "duplicate"],
        }

        matched_actions_with_pos = []
        for act, keywords in action_keyword_map.items():
            if act == "convert":
                if not ("docx" in lower or "office" in lower or ".doc" in lower):
                    continue
            if act == "safe_recycle":
                # Guard: If "hapus" is only part of "hapus halaman", skip matching safe_recycle
                if "hapus halaman" in action_text or "buang halaman" in action_text:
                    if not any(k in action_text for k in ["hapus file", "delete file", "hapus semua", "hapus dokumen", "buang ke tempat sampah"]):
                        continue
            positions = [action_text.find(kw) for kw in keywords if kw in action_text]
            if positions:
                matched_actions_with_pos.append((min(positions), act))

        matched_actions_with_pos.sort(key=lambda x: x[0])
        actions = [act for _, act in matched_actions_with_pos]

        intent.pipeline_operations = actions

        # 9. The first action decides which files match, e.g. Word files for "ubah dokumen docx ke PDF"
        first_action = actions[0] if actions else None
        if first_action == "convert":
            intent.file_extensions = sorted(OFFICE)
        elif first_action == "images_to_pdf":
            intent.file_extensions = sorted(IMAGES)

        # A new name ("ganti nama a.pdf menjadi b.pdf") is not a file to process
        if first_action in ("rename_file", "move_file", "copy_file", "convert"):
            intent.target_files = [
                f for f in intent.target_files
                if not re.search(r"\b(?:menjadi|jadi|as|ke|to)\s+['\"]?" + re.escape(f), p, re.IGNORECASE)
            ]

        if len(actions) > 1:
            intent.intent_type = "PIPELINE"
        elif len(actions) == 1:
            intent.intent_type = actions[0].upper()
        else:
            intent.intent_type = "GENERAL_QUERY"

        return intent
