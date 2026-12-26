---
name: local-privacy
description: Enforces privacy boundaries, air-gapped local execution, zero-content audit logging, and cloud consent gates.
---

# Local Privacy Skill

## Overview
Ensures that all operations inside ZEROo Local Document Agent respect the core tenet: **Local by Default**.

## Guidelines
* **Zero Egress:** Monitor and restrict outbound network connections during offline operations.
* **Audit Logging:** Record file path metadata, timestamps, and status codes. Never record document contents, text bodies, or user secrets into log files.
* **Explicit Cloud Consent:** Any request attempting to access third-party LLM or cloud services must be halted, presenting an exact payload inspection modal to the user.
