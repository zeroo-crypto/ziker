# ZEROo Local Document Agent — Implementation Roadmap

> **Lifecycle:** Phased Implementation Strategy  
> **Rule:** Strict sequential gating. Phase $N+1$ cannot begin until Phase $N$ tests and verification gates pass.

---

## Roadmap Overview

```mermaid
timeline
    title ZEROo Engineering Roadmap
    Phase 0 : Workspace Inspection : Architecture & Decisions : Baseline Docs
    Phase 1 : Core Infrastructure : Path Sanitizer & Sandbox : Temp Manager & Logger
    Phase 2 : PDF Engine Toolbox : Merge, Split, Compress : Rotate, Watermark, Meta
    Phase 3 : File System Engine : Search, Filter, Sort : Safe Stage & Move
    Phase 4 : OCR & Document Intel : Local OCR Bridge : Searchable PDF & Convert
    Phase 5 : Agent Orchestrator : Intent Parser : Plan Generator & Validator
    Phase 6 : Natural Language Engine : Multi-step Workflow : Error Recovery & Fallback
    Phase 7 : Privacy & Security Hardening : Boundary Enforcement : Audit Log Sanitizer
    Phase 8 : Testing & Quality Gates : Property & Malformed Tests : Benchmarking
    Phase 9 : Modern UI/UX : Dual-mode Workstation : Plan Diff & Stream Visualizer
    Phase 10 : Desktop Standalone Packaging : PyInstaller/Tauri/Electron : Offline Distribution
```

---

## Detailed Phases & Verification Gates

### Phase 0: Project Inspection & Architecture (COMPLETED)
* [x] Inspect workspace and system environment (Python 3.12, Node 26.8, Git available).
* [x] Establish architecture proposal & folder hierarchy.
* [x] Define deterministic tool interfaces and verification contracts.
* [x] Create core documentation: `docs/ARCHITECTURE.md`, `docs/ROADMAP.md`, `docs/DECISIONS.md`.
* **Gate 0 Verification:** PASSED. Complete documentation, clear technology selection, approval of architecture.

---

### Phase 1: Basic Local Document Infrastructure (COMPLETED)
* [x] Backend structure (`backend/app/core/`).
* [x] `PathSanitizer` & directory sandbox guard (prevent directory escape / path traversal).
* [x] `TempFileManager` with atomic write semantics and guaranteed context-managed cleanup.
* [x] Privacy-preserving `AuditLogger` (records operations without document contents).
* [x] Configuration manager (`config.py`) strictly enforcing `ALLOW_CLOUD_AI=False` by default.
* **Gate 1 Verification:** PASSED (100% unit test coverage for PathSanitizer, TempFileManager, and AuditLogger).

---

### Phase 2: PDF Toolbox (Deterministic Engine) (COMPLETED)
* [x] PyMuPDF Engine Implementation (`backend/app/engine/pdf/pymupdf_engine.py`):
  * [x] `merge_pdfs`, `split_pdf`, `compress_pdf`
  * [x] `rotate_pages`, `reorder_pages`, `delete_pages`, `extract_pages`
  * [x] `add_watermark`, `add_page_numbers`, `manage_metadata`
  * [x] `pdf_to_images`, `images_to_pdf`, `extract_text`
* [x] Deterministic verifier (`backend/app/engine/pdf/verifier.py`).
* **Gate 2 Verification:** PASSED (All deterministic operations verified with in-memory & file fixtures).

---

### Phase 3: File Management & Controlled File System Engine (COMPLETED)
* [x] Sandboxed filesystem operations (`backend/app/engine/filesystem/fs_engine.py`):
  * [x] `list_directory`, `filter_files`, natural `sort_files`
  * [x] `safe_copy`, `safe_move`
  * [x] `safe_recycle` with OS Recycle Bin (`send2trash`) integration.
* **Gate 3 Verification:** PASSED (Sandboxing enforced, destructive operations require explicit permission).

---

### Phase 4: OCR & Document Intelligence (COMPLETED)
* [x] Modular local OCR interface (`backend/app/engine/ocr/ocr_engine.py`):
  * [x] OpenCV bilateral filter & Otsu thresholding preprocessing.
  * [x] Native text detection bypass.
  * [x] Searchable sandwich PDF generator.
* [x] Office conversion status & DOCX extractor (`backend/app/engine/office/office_converter.py`).
* **Gate 4 Verification:** PASSED (Zero outbound bytes, native text bypass verified).

---

### Phase 5: Agent Orchestration Engine (COMPLETED)
* [x] Central Pydantic tool registry (`backend/app/agent/tool_registry.py`).
* [x] Deterministic intent parser (`backend/app/agent/intent_parser.py`) supporting Indonesian & English.
* [x] DAG execution planner (`backend/app/agent/planner.py`).
* [x] Safety classification & destructive operation gating.
* **Gate 5 Verification:** PASSED (Intent parsing and plan generation verified).

---

### Phase 6: Natural-Language Workflow & Error Recovery (COMPLETED)
* [x] Master Agent Orchestrator (`backend/app/agent/orchestrator.py`).
* [x] Error classifier and recovery engine (`backend/app/agent/recovery.py`).
* [x] End-to-end multi-step workflow execution with progress streaming.
* **Gate 6 Verification:** PASSED (Full multi-step pipeline verified with real document fixtures).

---

### Phase 7: Privacy & Security Hardening (COMPLETED)
* [x] Network boundary & air-gap guard (`backend/app/privacy/boundary.py`).
* [x] One-time explicit cloud consent tokens.
* [x] Zero-content audit logging (`backend/app/privacy/audit_logger.py`).
* **Gate 7 Verification:** PASSED (Zero document leaks, unapproved cloud calls rejected).

---

### Phase 8: Testing & Quality Gates (COMPLETED)
* [x] 48 automated unit and end-to-end tests passing under `pytest`.
* [x] Full coverage across PDF mutations, sandboxing, API routes, and agent pipelines.
* **Gate 8 Verification:** PASSED (48/48 tests green in < 2 seconds).

---

### Phase 9: Modern Professional UI/UX Workstation (COMPLETED)
* [x] Minimalist, utilitarian workstation UI (`backend/app/static/index.html`, `styles.css`, `app.js`).
* [x] Dual-mode workstation: Direct Toolbox + Natural Language Agent Orchestrator.
* [x] Drag & drop, plan preview, progress reporting, and confirmation modals.
* [x] FastAPI server mounting and one-click launcher (`run.py`).
* **Gate 9 Verification:** PASSED (Interactive workstation verified).

---

### Phase 10: Packaging & Standalone Distribution
* **Focus:** Zero-hassle local installation on Windows.
* **Deliverables:**
  * Standalone single-executable or lightweight bundle (e.g., PyInstaller / Tauri / PyWebView).
  * Bundled Python runtime and dependencies for 100% offline portability.
  * User documentation and quick start guide.
* **Gate 10 Verification:** Clean run on fresh Windows machine without external dependencies pre-installed.
