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

### ADR-006: Windows Desktop Application with pywebview, PyInstaller, and Inno Setup (KT1)
* **Status:** ACCEPTED (26 December 2026, after stage T1 passed on Windows 11)
* **Context:** The backend is already Python. Tauri would add Rust and a sidecar process.
* **Decision:** Use **pywebview** (WebView2) for the window, **PyInstaller** in *onedir* mode for packaging, and **Inno Setup** for the installer. Closes OPEN DECISION 01 with Option A.
* **Consequences:** Requires the WebView2 runtime. The web version (`pdf agent`) keeps working. `packaging/build.ps1` builds everything from a clean environment in `build/venv` with the package versions of `packaging/versions.txt`, because PyInstaller would otherwise add unrelated packages of the computer (done in T6). The installer works per user, without administrator rights. The program is not digitally signed. WebView2 makes connections of its own, so `desktop/main.py` starts it with rules that resolve no address except `127.0.0.1`; to check this, look at the connections of the `msedgewebview2.exe` processes, not only at the requests of the page.

---

### ADR-007: One Window with Six Pages (KT2)
* **Status:** ACCEPTED (user decision, 26 December 2026), done in T3
* **Context:** Windows inside a window give two sets of window buttons with different meanings.
* **Decision:** The application has one window with six pages that fill it. There is no wallpaper and no floating panel. The menu bar is the top edge of the window and the Dock is a bar inside it, attached to the bottom edge; the Dock switches pages. The user refined this when approving the T3 design in `design/PDF-Agent-satu-jendela.figcraft`: one window, one set of window buttons, and minimizing once hides everything.
* **Consequences:** The window logic in `macos.js` is gone. The web version has the same layout without window buttons. Animations L1, L4, and W8 in `docs/MOTION_SPEC.md` mention the wallpaper and must be adapted in T4.

---

### ADR-008: Window without the Windows Title Bar (KT3)
* **Status:** ACCEPTED (26 December 2026)
* **Context:** The menu bar must also be the title bar. The `frameless` option of pywebview 6.2 removes the native border, so the window can no longer be resized from its edges.
* **Decision:** Keep the normal window styles and only give the title bar area to the page (`WM_NCCALCSIZE`, in `desktop/frame.py`). The menu bar is the drag area through `app-region: drag`; its red, yellow, and green buttons close, minimize, and maximize the application.
* **Consequences:** Resizing and maximizing stay native. The top resize edge needs a small invisible child window, and the size must be protected from a WinForms correction when the window is restored. Files cannot be dropped on the empty area of the menu bar, because Windows treats it as a title bar.

---

### ADR-009: FastAPI on 127.0.0.1 with a Random Port and a Session Token (KT4)
* **Status:** ACCEPTED (26 December 2026). Random port done in T1, session token in T2
* **Context:** The API and its tests stay usable, but other local programs and web pages must not be able to call it.
* **Decision:** The desktop application starts FastAPI in a thread on a free port chosen by Windows. Every `/api/*` request must carry a session token.
* **Consequences:** The token is made at every start and written only into the page at `/`. Requests without it get 401. Requests with an unknown `Host` or `Origin` get 403, and no CORS headers are sent. After a restart, pages that were already open must be reloaded. The token keeps out websites, not other programs that run under the same Windows user.

---

### ADR-010: Application Data in `%LOCALAPPDATA%\ZIKer\` (KT5, renamed by ADR-012)
* **Status:** ACCEPTED (26 December 2026)
* **Context:** The installation folder is often read-only, and logs must not be mixed with source code.
* **Decision:** Settings, the audit log, and temporary files of the desktop application are stored there (`desktop/paths.py`).
* **Consequences:** The desktop application starts with an empty audit log. The old `zeroo_audit.jsonl` is not imported or deleted.

---

### ADR-011: The Agent Never Replaces an Existing File
* **Status:** ACCEPTED (27 December 2026)
* **Context:** The agent saves its results next to the source files under fixed names such as `merged.pdf`. A second run, or a file of the user with the same name, was replaced without a question. ADR-003 asks for a confirmation only for moving, renaming, and deleting.
* **Decision:** A new result gets the next free name (`merged_2.pdf`), and the plan shows that name. Parts and images of one document share one name. Copy, move, and rename keep the requested name and refuse one that exists. Every engine checks its result before the file takes its final name.
* **Consequences:** Running an instruction again adds files instead of refreshing them, and "all PDF files in this folder" includes earlier results; the plan lists the files before it runs. Names are chosen when a step starts, so a file that another program creates during that step is not noticed.

---
### ADR-012: The Application Is Called ZIKer
* **Status:** ACCEPTED (28 December 2026)
* **Context:** The user chose a new name for the application, which was called ZEROo PDF Agent.
* **Decision:** Everything the user sees says **ZIKer**. The command `pdf agent` keeps working. Internal keys keep their old spelling (`X-ZEROO-Token`, `zeroo-*` in localStorage, `zeroo_audit.jsonl` and `.zeroo_tmp` in the project folder), because a new spelling would only lose stored preferences.
* **Consequences:** `%LOCALAPPDATA%\ZEROo\PDFAgent` is renamed to `%LOCALAPPDATA%\ZIKer` at the first start. The installer has a new AppId and removes the old program first, without its data.

---

### ADR-013: Redaction Removes Content Instead of Covering It
* **Status:** ACCEPTED (28 December 2026)
* **Context:** A black box over a text leaves the text in the file. PyMuPDF removes content under an area, but it also takes letters from the lines above and below, and it leaves the same content in other places of the file.
* **Decision:** `protection.py` removes text through the middle of its letters, blanks the pixels of images, and removes drawings, fields, comments, and links under an area. It also empties title, author, XMP, attachments, thumbnails, and the structure tree, and replaces bookmarks that contain a removed text. The result is written as a new file without earlier versions, then opened again: text that is left under an area makes the operation fail.
* **Consequences:** The same words elsewhere on the pages stay unless they are marked; the search marks all of them. Tagged documents lose their accessibility structure. A vector shape that a box only partly touches is removed as a whole when it has curves or many lines.

---

### ADR-014: Our Own Reader for PDF to Word and Excel
* **Status:** ACCEPTED (28 December 2026)
* **Context:** `pdf2docx` 0.5.13 (MIT) was tried on sample documents. A page with /Rotate came out empty, and in a bank statement without lines it filled empty cells with amounts of other rows. It also needs `opencv-python-headless`, which overwrites the files of `opencv-python`.
* **Decision:** `layout.py` finds paragraphs, columns, tables with and without lines, charts, and pictures on a page. `to_word.py` writes them with `python-docx`, `to_excel.py` with `openpyxl` (MIT, the only new dependency). Empty cells stay empty. In Excel only amounts and dates become values; numbers with leading zeros, more than 15 digits, or the shape of an account or phone number stay text, and no text is written as a formula.
* **Consequences:** Charts become pictures, links and lines under text are not kept, and a scan needs OCR first. The page counts the letters that arrived in Word and warns when some are missing. The results were compared in Microsoft Word with samples and with manuals of installed programs of 6, 8, and 94 pages, which kept their page count. Documents of the user have not been tried yet.

---

## 2. OPEN DECISIONS (Marked for Explicit Clarification / Evaluation)

### [OPEN DECISION 01] Desktop Wrapper vs. Local Browser Workstation
* **Status:** CLOSED on 26 December 2026, see ADR-006 (Option A).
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
