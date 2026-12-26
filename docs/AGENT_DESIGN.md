# ZEROo Local Document Agent — Agent Orchestration Design

> **Pattern:** Plan-and-Solve with Deterministic Tool Delegation & Strict Verification.

---

## 1. Core Workflow Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Desktop / Web UI
    participant Parser as Intent Parser
    participant Planner as DAG Planner
    participant Perm as Permission Gate
    participant Exec as Execution Manager
    participant Tool as Deterministic Tool
    participant Verifier as Verification Manager
    participant Logger as Privacy Audit Logger

    User->>UI: Natural Language Request
    UI->>Parser: Parse Request
    Parser->>Planner: Extracted Parameters & Goals
    Planner-->>UI: Display Proposed Execution Plan
    
    alt Destructive Operation Present
        UI->>User: Request Confirmation (Impact Diff)
        User->>UI: Approve Plan
    end

    UI->>Perm: Submit Plan with Approval Token
    Perm->>Exec: Dispatch Execution Pipeline
    
    loop For Each Step in Plan
        Exec->>Tool: Execute Step Deterministically
        Tool-->>Exec: Return Execution Result
        Exec->>Verifier: Run Post-flight Verification
        alt Verification Passed
            Verifier-->>Exec: Verified OK
            Exec->>Logger: Log Metadata (Zero Document Content)
            Exec-->>UI: Stream Step Progress (✓ Step Complete)
        else Verification Failed
            Verifier-->>Exec: Error / Mismatch Details
            Exec->>Exec: Trigger Error Recovery / Fallback
            Exec-->>UI: Report Warning & Recovery Status
        end
    end

    Exec-->>UI: Final Execution Report & Deliverables
    UI-->>User: Display Formatted Summary & Action Links
```

---

## 2. Intent Parsing & Slot Extraction

The agent deconstructs natural language inputs into a structured schema:

```json
{
  "intent": "BATCH_COMPRESS_AND_ORGANIZE",
  "source_directory": "./Downloads",
  "filters": {
    "file_extension": [".pdf"],
    "min_size_mb": 20
  },
  "sort_order": {
    "by": "filename",
    "ascending": true
  },
  "operations": [
    {
      "tool": "pdf_compress",
      "params": { "quality": "medium" }
    }
  ],
  "destination_directory": "./Compressed",
  "post_action": "preserve_originals"
}
```

---

## 3. Plan Generation & Safety Gating

1. **Step-by-Step Execution Plan:**
   * Step 1: `fs_list_dir` on source folder.
   * Step 2: `fs_filter_files` (filter size > 20MB, `.pdf`).
   * Step 3: `fs_sort_files` (sort by name).
   * Step 4: For each matching file $\rightarrow$ execute `pdf_compress`.
   * Step 5: Verify compressed file size and readability.
   * Step 6: `fs_safe_move` to destination folder.
   * Step 7: Emit final audit report.
2. **Safety Classification:**
   * If any step involves file deletion or in-place overwrite, the execution manager pauses and emits a `REQUIRES_USER_CONFIRMATION` event with an impact diff before proceeding.
