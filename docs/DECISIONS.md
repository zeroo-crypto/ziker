# ZEROo Local Document Agent — Architecture Decision Records (ADR) & Decisions Log

> **Context:** Architectural, Security, and Engineering decisions taken for ZEROo Local Document Agent.

---

## 1. Confirmed Architectural Decisions

### ADR-001: Python 3.12 Backend with FastAPI for Core Services
* **Status:** ACCEPTED
* **Context:** The system requires high-speed manipulation of binary PDF files, integration with C/C++ libraries (MuPDF), image processing (Pillow, OpenCV), and potential AI orchestrator runtimes. Python 3.12.10 is already verified on the host system.
* **Decision:** Use Python 3.12 with FastAPI for the local backend service running strictly on `127.0.0.1` with a localized session security token.
* **Consequences:** Provides fast asynchronous endpoint handling, strong Pydantic typing for all tool schemas, immediate compatibility with AI SDKs, and modular testability via `pytest`.

---

### ADR-002: PDF Engine — PyMuPDF (`fitz`) as Primary Engine with `pypdf` as Pure-Python Fallback
* **Status:** ACCEPTED
* **Context:** PDF operations must be deterministic, blazingly fast, and capable of handling complex vector graphics, fonts, bookmarks, watermarks, rendering, and compressions without degrading document fidelity.
* **Decision:**
  * Adopt **PyMuPDF (`fitz`)** as the primary PDF engine. It wraps Artifex MuPDF (C library), providing top-tier rendering speed, robust PDF compression, page reordering, extraction, and text layer extraction.
  * Use **`pypdf`** as an auxiliary pure-Python fallback for specific structural operations or lightweight inspection where C-extension overhead is undesirable.
* **Consequences:** Requires `pip install pymupdf`. PyMuPDF is licensed under GNU AGPL / Commercial (or open source compatible); for local self-hosted use, it satisfies all operational requirements.

---

### ADR-003: Strict Human-in-the-Loop Confirmation for Destructive Actions
* **Status:** ACCEPTED
* **Context:** Users may ask natural-language questions like *"Clean up all duplicate files"* or *"Compress and delete old originals"*. Unchecked AI execution could lead to irreversible data loss.
* **Decision:**
  * Classify every tool into `READ_ONLY`, `REVERSIBLE_WRITE` (creates new file), and `DESTRUCTIVE` (moves, overwrites, or deletes).
  * Any plan containing `DESTRUCTIVE` operations must pause and render an explicit confirmation modal with an exact file impact diff before proceeding.
  * For deletions, integrate with system recycle bin (`send2trash`) instead of permanent unlinking wherever feasible.
* **Consequences:** Prevents catastrophic mistakes while preserving fluid user workflow for harmless operations (e.g., viewing, non-destructive merging).

---

### ADR-004: Strict Zero-Content Audit Logging
* **Status:** ACCEPTED
* **Context:** Enterprise and privacy-conscious users require traceability without risk of sensitive document contents (PII, financial numbers, proprietary text) leaking into log files.
* **Decision:** Audit logs record solely metadata: timestamp, execution ID, tool name, input file paths (or hashed paths if configured), output paths, duration, and status code. Document text, image streams, and prompt extracts are strictly prohibited from entering persistent logs.
* **Consequences:** Full operational auditability with zero privacy liability.

---

### ADR-005: Decoupled AI Layer from Deterministic Document Engine
* **Status:** ACCEPTED
* **Context:** AI models hallucinate, change behavior across versions, and consume unpredictable token budgets. Document processing must be 100% deterministic and verifiable.
* **Decision:** The Document Toolbox is completely independent of the AI agent. The AI agent acts strictly as a planner that outputs typed tool calls (JSON/Pydantic). The execution engine then executes deterministic Python functions and verifies their results.
* **Consequences:** The entire toolbox functions flawlessly even if the user has no AI model configured or is completely offline.

---

## 2. OPEN DECISIONS (Marked for Explicit Clarification / Evaluation)

### [OPEN DECISION 01] Desktop Wrapper vs. Local Browser Workstation
* **Issue:** How should the frontend be packaged and presented to the end user?
* **Options:**
  1. **Option A (Tauri / PyWebView Desktop App):** Native window wrapper running the React frontend, spawning and controlling the local Python backend as a sidecar process. Gives a true standalone desktop app feeling with native OS menu and system tray.
  2. **Option B (Local Web App):** Launcher script starts local Python FastAPI server and opens user's default web browser (`http://localhost:PORT`) with PWA capabilities. Lightweight, zero native build toolchain required.
  3. **Option C (Electron App):** High compatibility, but larger memory and binary footprint.
* **Recommendation:** Start with **Option B (Local Web Workstation with Vite/React)** for rapid iteration in Phases 1–9, and evaluate **Option A (Tauri or PyWebView)** during Phase 10 packaging.

---

### [OPEN DECISION 02] Local OCR Engine & Distribution on Windows
* **Issue:** Tesseract is not currently present on the user's Windows PATH. How should local OCR be provided?
* **Options:**
  1. **Option A (Tesseract Binary Bridge):** Check for existing Tesseract installation at standard paths (`C:\Program Files\Tesseract-OCR\tesseract.exe`) and provide a one-click configuration or installer download link.
  2. **Option B (Bundled ONNX / RapidOCR / Surya):** Integrate a self-contained Python OCR engine (such as RapidOCR via ONNX Runtime) that requires no system-level installer.
  3. **Option C (Hybrid Strategy):** Use PyMuPDF's built-in text detection first; if scanned image, allow user to specify Tesseract path or activate a lightweight local ONNX OCR provider.
* **Current Status:** Marked as OPEN DECISION. Modular OCR interface will be implemented first so either engine can be plugged in without changing the core toolbox.

---

### [OPEN DECISION 03] Office Document Conversion Engine on Windows
* **Issue:** Headless LibreOffice (`soffice.exe`) is not currently on PATH. How should DOCX/XLSX/PPTX to PDF conversion be handled?
* **Options:**
  1. **Option A (LibreOffice CLI):** Require or detect installed LibreOffice on the machine.
  2. **Option B (Windows COM Automation via `pywin32`):** If the user has Microsoft Office installed, automate Word/PowerPoint via native Windows COM interface (`win32com.client`) directly to export to PDF locally with 100% fidelity.
  3. **Option C (Pure-Python Conversion for DOCX):** Use `python-docx` for document manipulation and warn when full layout PDF rendering requires LibreOffice or MS Word.
* **Current Status:** Marked as OPEN DECISION. Will provide auto-detection: check for MS Word via COM first, then LibreOffice, then gracefully notify if neither is available.

---

### [OPEN DECISION 04] Default Local AI Engine Provider
* **Issue:** Which local AI runtime should be prioritized for agent planning when running 100% offline?
* **Options:**
  1. **Option A (Ollama):** Connect to `http://localhost:11434` (standard local LLM runner supporting models like Llama 3.2, Qwen 2.5, DeepSeek R1).
  2. **Option B (Local OpenAI-Compatible API):** Allow user to point to any local API endpoint (LM Studio, vLLM, LocalAI, Jan).
  3. **Option C (Rule-Based Regex & Semantic Intent Parser):** For core commands (merge, split, compress), provide a deterministic rule-based parser that requires zero LLM tokens, falling back to LLM only for ambiguous or complex prompts.
* **Current Status:** Marked as OPEN DECISION. The architecture will provide Option C (Rule-based Intent Parser) as standard offline baseline, supplemented by Option B (OpenAI-compatible local endpoint including Ollama).
