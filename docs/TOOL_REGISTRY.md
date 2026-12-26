# ZEROo Local Document Agent — Deterministic Tool Registry

> **Purpose:** Authoritative specification of all deterministic document processing tools, their Pydantic schemas, pre-flight conditions, and post-flight verifications.

---

## 1. Tool Taxonomy

| Tool Name | Action Class | Input | Output | Verification Rule |
| :--- | :--- | :--- | :--- | :--- |
| `pdf_merge` | Reversible Write | List of PDF paths | Merged PDF path | Output pages == $\sum$ Input pages |
| `pdf_split` | Reversible Write | PDF path, page ranges | Directory of split PDFs | $\sum$ Split pages == Extracted pages |
| `pdf_compress` | Reversible Write | PDF path, quality level | Compressed PDF path | Output readable; size <= input |
| `pdf_rotate` | Reversible Write | PDF path, rotation map | Rotated PDF path | Page count matches; rotations applied |
| `pdf_reorder` | Reversible Write | PDF path, page order array | Reordered PDF path | Page count matches; order verified |
| `pdf_delete_pages` | Reversible Write | PDF path, pages list | Modified PDF path | Page count == original - len(deleted) |
| `pdf_extract_pages`| Reversible Write | PDF path, pages list | Extracted PDF path | Page count == len(extracted) |
| `pdf_watermark` | Reversible Write | PDF path, text/image spec | Watermarked PDF path | Page count preserved; readable |
| `pdf_add_page_nums`| Reversible Write | PDF path, style spec | Numbered PDF path | Page count preserved; readable |
| `pdf_metadata` | Reversible Write | PDF path, metadata dict | Updated PDF path | Metadata fields match request |
| `pdf_to_images` | Reversible Write | PDF path, format, dpi | List of image paths | Image count == page count |
| `images_to_pdf` | Reversible Write | List of image paths | PDF path | PDF page count == image count |
| `extract_text` | Read-Only | PDF path | String content | Non-empty if text stream exists |
| `ocr_document` | Reversible Write | PDF/Image path, lang | Searchable PDF path | Text layer searchable; layout preserved |
| `fs_list_dir` | Read-Only | Dir path, recursive | File metadata list | Paths within sandbox boundary |
| `fs_filter_files`| Read-Only | Dir path, filters | Filtered file list | Files match criteria |
| `fs_sort_files` | Read-Only | File list, sort key | Sorted file list | Order verified |
| `fs_safe_move` | Destructive | Source, Dest | Moved path | Source recycled; dest exists |
| `fs_safe_recycle`| Destructive | File path | Status | File in recycle bin; absent from origin |

---

## 2. Standard Tool Contract (Python Template)

Every tool in ZEROo implements the `BaseDocumentTool` interface:

```python
from pydantic import BaseModel
from typing import Any, Dict

class ToolResult(BaseModel):
    success: bool
    output_path: str | None = None
    data: Dict[str, Any] = {}
    error_message: str | None = None
    verification_passed: bool = False
    metrics: Dict[str, Any] = {} # e.g. bytes saved, duration_ms

class BaseDocumentTool:
    name: str
    description: str
    is_destructive: bool = False

    def validate_preconditions(self, **kwargs) -> bool:
        """Validate file existence, mime types, and path safety."""
        raise NotImplementedError

    def execute(self, **kwargs) -> ToolResult:
        """Execute deterministic binary operation."""
        raise NotImplementedError

    def verify_postconditions(self, result: ToolResult, **kwargs) -> bool:
        """Deterministically verify result integrity."""
        raise NotImplementedError
```
