---
name: testing
description: Automated test suites, sample PDF generators, malformed file fuzzing, and regression validation for ZEROo.
---

# Testing Skill

## Overview
Ensures system reliability and regression prevention across deterministic tools, file management, agent planners, and security boundaries.

## Guidelines
* **Sample Test Fixtures:** Generate synthetic, uncorrupted, and malformed sample PDFs on-the-fly without containing proprietary or personal data.
* **Property-Based Testing:** Test boundary cases (empty files, single-page PDFs, massive 1000-page files, encrypted PDFs, zero-byte inputs).
* **Security Test Harness:** Test directory traversal strings (`../../../windows/system32`), symlinks, and forbidden filename characters.
