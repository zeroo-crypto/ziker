---
name: ocr
description: Local optical character recognition (OCR) interface for English, Indonesian, and scanned PDFs to generate searchable PDFs.
---

# OCR Skill

## Overview
Governs local optical character recognition. Strictly runs offline; never transmits image data or document scans to cloud OCR APIs without explicit user consent.

## Guidelines
* **Native Text First:** Check if a PDF already contains an extractable text stream before initiating compute-heavy OCR.
* **Preprocessing:** Run image deskewing, binarization, and contrast enhancements prior to OCR.
* **Searchable PDF:** Embed OCR text as an invisible text layer overlay on top of original scans to preserve formatting and visual clarity.
