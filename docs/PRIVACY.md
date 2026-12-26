# ZEROo Local Document Agent — Privacy & Security Specification

> **Guiding Principle:** Local by Default, Zero Silent Egress, Explicit Consent Gates.

---

## 1. Threat Matrix & Privacy Invariants

| Invariant | Enforcement Mechanism | Failure Mode |
| :--- | :--- | :--- |
| **No Document Uploads** | All file streams are processed by local binary libraries (`fitz`, `PIL`). No cloud API endpoint receives document bytes. | Operation aborted if outbound request to unauthorized domain is intercepted. |
| **No Silent Network Egress** | Network guard enforces air-gap in local mode. Sockets blocked except localhost loopback (`127.0.0.1`). | Socket connection attempt raises `PrivacyViolationException`. |
| **Zero Document Content in Logs** | Custom log formatter strips any document body or text payload before writing to disk. | Audit records strictly store `{timestamp, tool, file_count, status, duration}`. |
| **Safe Temp File Handling** | Temporary artifacts created under secured sandbox directories; auto-purged on context exit. | Isolated temp directory purged upon app exit or operation completion. |
| **Path Traversal Shield** | Path sanitizer resolves canonical target paths and verifies they reside inside allowed roots. | Access denied with `PathSecurityViolation`. |

---

## 2. Cloud AI Approval Protocol (Opt-In Only)

If a user explicitly requests a feature requiring an external LLM (e.g. asking a cloud model to summarize a document):
1. **Pre-flight Alert:** Display a modal detailing:
   * Target Provider (e.g., OpenAI, Anthropic, Google Gemini).
   * Exact Data Transmitted (character count, specific prompt snippet, metadata).
   * Reason for transmission.
2. **Explicit Consent Token:** The request will NOT proceed until the user clicks "Allow Once" or "Allow for Session".
3. **Payload Sanitization:** Document binaries are never sent. If text summarization is approved, only the sanitized text is sent over TLS.

---

## 3. Sandboxing & Safe Deletion Policy

* **Directory Whitelisting:** Operations can only target directories selected by the user via file picker or explicitly configured workspace paths.
* **Safe Deletions:** Any tool performing a delete operation uses the OS recycle bin (e.g. `send2trash`) or moves files to a designated `.zeroo_trash` quarantine rather than executing immediate permanent unlinks.
* **Filename Sanitization:** All output filenames are sanitized to prevent shell injection, hidden dotfiles, or Windows reserved device names (`CON`, `PRN`, `AUX`, `NUL`, etc.).
