---
name: file-management
description: Sandboxed local filesystem operations, directory listing, regex/size filtering, sorting, and safe deletion.
---

# File Management Skill

## Overview
Provides safe, constrained filesystem tools for the ZEROo agent. Arbitrary shell access or unvetted filesystem path traversal is strictly prohibited.

## Guidelines
* **Path Boundaries:** Validate all target paths against the user-designated directory roots.
* **Filter & Sort:** Implement deterministic sorting by filename (natural sort), file size, modification date, and extension.
* **Safe Deletions:** Always route destructive deletions through `send2trash` (recycle bin) or quarantine staging. Never invoke immediate unlinks without explicit user confirmation.
