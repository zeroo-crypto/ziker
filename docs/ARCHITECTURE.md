# ZEROo Local Document Agent — Architecture Blueprint

> **Status:** APPROVED (Phase 0)  
> **Classification:** Core System Architecture  
> **Principles:** Local-First | Privacy-First | Deterministic Execution | Verifiable AI

---

## 1. Executive Summary & Core Philosophy

**ZEROo Local Document Agent** is a privacy-first, desktop/local-first document engineering and automation suite. It bridges two paradigms:
1. **Document Toolbox (Deterministic Layer):** A high-performance, verifiable document processing engine offering iLovePDF-grade capabilities (merge, split, compress, watermark, rotate, OCR, convert) operating 100% offline.
2. **AI Agent (Orchestration Layer):** A natural-language planning and orchestration layer that turns high-level human intents (e.g., *"Find all PDFs over 20MB in Downloads, compress them, and sort by date"*) into verifiable, executable, and reversible tool execution plans.

### Core Commandments
* **Reliability > AI Cleverness:** AI never attempts direct binary manipulation or ad-hoc file parsing. All document mutations are handled by battle-tested deterministic engines.
* **Privacy > Convenience:** No telemetry, zero silent outbound network calls, no cloud document leaks. Default configuration is strictly air-gapped.
* **Verification > Assumption:** Every operation requires pre-flight checks (file presence, header validity) and post-flight verification (page count integrity, size ratio, readability).
* **Explainable & Safe Operations:** Destructive operations (delete, overwrite, move) enforce explicit human preview and approval before execution.

---

## 2. High-Level System Architecture

```mermaid
graph TD
    UI["Frontend Client (Desktop/Local Web UI)"]
    
    subgraph SecurityBoundary["Local Privacy & Security Boundary"]
        PermMgr["Permission Manager (Human-in-the-Loop)"]
        NetBoundary["Network Boundary & Outbound Guard"]
        PathSanitizer["Path Sanitizer & Sandboxing"]
        AuditLogger["Audit Logger (Zero Document Content)"]
        TempManager["Secure Temp File Lifecycle Manager"]
    end
    
    subgraph AgentLayer["Agent Orchestration Layer"]
        IntentParser["Intent Parser & Classifier"]
        Planner["Execution Planner (DAG / Step Engine)"]
        ToolSelector["Tool Selector & Schema Validator"]
        ExecManager["Execution Manager"]
        Verifier["Verification Manager"]
        Recovery["Error Recovery & Fallback Engine"]
    end

    subgraph ToolRegistry["Deterministic Tool Registry"]
        PDFEngine["PDF Engine (PyMuPDF / pypdf)"]
        OCREngine["OCR Engine (Local Tesseract / Native Layer)"]
        ImageEngine["Image Engine (Pillow / OpenCV)"]
        OfficeEngine["Office Converter (LibreOffice CLI / python-docx)"]
        FSEngine["Controlled File System Engine"]
    end

    subgraph AIProviderLayer["AI Provider Layer (Separated)"]
        LocalLLM["Local LLM (Ollama / Local OpenAI Endpoint)"]
        CloudLLM["Optional Cloud LLM (Explicit Approval Only)"]
    end

    UI -->|User Instruction / Direct Tool Action| PermMgr
    PermMgr -->|Direct Mode| ToolRegistry
    PermMgr -->|Agent Mode| IntentParser
    
    IntentParser -->|Metadata / Prompts Only| LocalLLM
    LocalLLM -.->|If authorized & needed| CloudLLM
    
    IntentParser --> Planner
    Planner --> ToolSelector
    ToolSelector --> PermMgr
    PermMgr --> ExecManager
    ExecManager --> ToolRegistry
    ToolRegistry --> PathSanitizer
    ToolRegistry --> TempManager
    ExecManager --> Verifier
    Verifier -->|Verification Failed| Recovery
    Recovery -.->|Fallback Plan| ExecManager
    Verifier -->|Success Report| UI
    ExecManager --> AuditLogger
```

---

## 3. Layer Breakdown & Responsibilities

### 3.1. User Interface (UI/UX)
* **Design Philosophy:** Minimalist, utilitarian, modern software workstation (inspired by Linear, Raycast, and iLovePDF). No gratuitous AI glows or distracting gradients.
* **Dual Operation Modes:**
  * **Toolbox Mode:** Direct click-and-drag visual tools (Merge, Split, Compress, Rotate, Watermark, Convert) for users wanting instant manual tasks.
  * **Agent Command Mode:** Natural language input bar with plan visualization, human confirmation gates, real-time step progress, and diff previews.
* **Technology:** Local Web App / Desktop wrapper (React + Vite + Tailwind CSS + Lucide Icons), connecting via local IPC/REST to the backend engine running on `127.0.0.1`.

### 3.2. Security, Privacy & Sandboxing Layer
The security layer sits between the user, agent, and system resources.
1. **Network Boundary:**
   * Air-gapped by default.
   * Any cloud AI call requires per-request explicit user consent detailing the exact payload (metadata or text chunk).
   * Binary documents are NEVER transmitted to cloud AI endpoints under any circumstances.
2. **Filesystem Sandboxing & Path Sanitizer:**
   * Whitelist-based directory access (e.g., active project folder, selected user directory).
   * Strict defense against Path Traversal (`../`, absolute path escapes, Windows alternate data streams).
   * Safe filename generation (normalizing Unicode, removing illegal characters).
   * Rejection of symbolic links pointing outside allowed roots.
3. **Temporary File Lifecycle Manager:**
   * Isolated temporary directory (`.zeroo_tmp/` or OS secure temp) with automatic cleanup hooks on process exit or error.
   * Atomic file writes (write to `.tmp`, verify, then atomic rename/replace) to prevent file corruption.
4. **Audit Logger:**
   * Records timestamps, tool name, file paths, status (success/failure), execution duration.
   * Strictly forbids logging document content, extracted text bodies, or user secrets.

### 3.3. Deterministic Document Engine (Toolbox)
All document operations are implemented as pure, standalone, deterministic Python modules with standard schemas.
* **PDF Engine:**
  * **Primary:** `PyMuPDF` (`fitz`) — high-performance C-backed rendering, page manipulation, compression, bookmarking, text layer extraction, and image extraction.
  * **Secondary / Fallback:** `pypdf` — pure Python fallbacks for metadata inspection or quick structural repairs.
  * **External Tools:** `qpdf` / `Ghostscript` (optional, detected dynamically for aggressive PDF linearization and extreme compression).
* **OCR Engine:**
  * Native PDF text extraction pre-check (avoids redundant OCR if text layer exists).
  * Modular Local OCR interface (Tesseract OCR via CLI wrapper / pytesseract, or modular lightweight models).
  * Generates searchable PDF (Sandwich PDF) retaining original image layer.
* **Image Engine:**
  * `Pillow` & `OpenCV` for image preprocessing (deskewing, binarization, contrast adjustment) and Image-to-PDF / PDF-to-Image batch conversions.
* **Office Converter Engine:**
  * Headless LibreOffice CLI bridge for `.docx`, `.xlsx`, `.pptx` conversion to PDF.
  * `python-docx` for lightweight native metadata extraction and DOCX manipulation.
* **Filesystem Engine:**
  * Safe file operations: `list_dir`, `filter_files`, `sort_files`, `copy_file`, `move_file`, `create_dir`, `recycle_file`.
  * Destructive operations (`delete`, `move`) require explicit staging and user confirmation tokens.

### 3.4. AI Agent Orchestrator Layer
The agent does not touch documents directly. It acts strictly as a **Planner & Tool Coordinator**.
* **Intent Parser:** Deconstructs user prompt into a structured intent with parameters (file filters, sorting rules, operations sequence, output destination).
* **Planner:** Generates a Directed Acyclic Graph (DAG) or sequential plan of deterministic tool invocations.
* **Tool Selector & Schema Validator:** Validates arguments against strict Pydantic schemas before executing.
* **Execution Manager:** Executes plan step-by-step with status events streamed to the UI.
* **Verification Manager:** Executes deterministic post-conditions after every step.
* **Error Recovery Engine:** Intercepts tool errors (e.g., password-protected PDF, corrupted stream) and attempts graceful fallbacks (alternate parser, prompt user for password, isolate corrupted file).

---

## 4. Verification Framework

Every tool registered in ZEROo must declare:
1. `PreConditions(params)`: Validates input file existence, permissions, and magic numbers (`%PDF-1.x`).
2. `Execute(params) -> Result`: Deterministic execution.
3. `PostConditions(params, result) -> VerificationReport`:
   * **Merge:** `output_pages == sum(input_pages)`.
   * **Compress:** `output_size <= input_size` (if larger, preserve original and notify user), `output_is_readable == True`.
   * **Split / Extract:** Page count equals requested slice; output headers valid.
   * **OCR:** Output PDF contains searchable text stream while preserving page count.
   * **Conversion:** Output file exists, is non-zero in size, and can be parsed by target reader.

---

## 5. Security & Threat Modeling

| Threat Vector | Mitigation Strategy |
| :--- | :--- |
| **Path Traversal / Escape** | Canonical path resolution (`os.path.realpath`) against allowed directory boundary; reject any path outside boundary. |
| **Malicious / Corrupted PDFs** | Sandboxed parser calls with resource limits (memory & timeout). Strict try-catch isolation. |
| **Decompression Bomb (Zip/PDF)** | Pre-check uncompressed stream size limits before allocating buffers. |
| **Accidental File Deletion** | Destructive actions use Windows Recycle Bin (`send2trash`) or staging quarantine instead of hard unlinking, requiring explicit user prompt. |
| **Silent Cloud Leaks** | Outbound network guard intercepts any external HTTP/socket call. Cloud provider adapter is strictly opt-in and disabled by default. |
| **Temp File Bloat** | Context-managed temp directories with guaranteed post-execution cleanup. |

---

## 6. Local Agent Integration with Antigravity Skills

To ensure full compatibility with the Antigravity workspace ecosystem, custom deterministic skills are organized under `.agents/skills/`:
* `pdf-engine/SKILL.md`: Deterministic PDF manipulation recipes.
* `document-processing/SKILL.md`: Document workflows and pipelines.
* `file-management/SKILL.md`: Sandboxed filesystem operations.
* `local-privacy/SKILL.md`: Privacy guards and audit checklists.
* `verification/SKILL.md`: Pre-flight and post-flight test matrices.
