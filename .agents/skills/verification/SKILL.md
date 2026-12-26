---
name: verification
description: Pre-flight and post-flight deterministic verification matrices for document processing and file mutations.
---

# Verification Skill

## Overview
Implements the core principle: **Verification > Assumption**. No tool execution is marked as successful without verifying its post-conditions against physical file outputs.

## Verification Matrix
* **Merge:** Validate output file exists, has valid magic bytes `%PDF-`, and page count equals the exact sum of input file pages.
* **Compress:** Ensure output file is readable, not empty, and size is smaller than the original. If larger, rollback to original and notify user.
* **Split/Extract:** Ensure all output files exist, have expected page counts, and no pages are missing or duplicated.
* **Conversion:** Ensure output opens successfully in destination parser and contains non-empty stream data.
