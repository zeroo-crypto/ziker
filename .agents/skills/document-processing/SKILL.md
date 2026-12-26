---
name: document-processing
description: Unified multi-format document pipelines, image-to-PDF, PDF-to-image, and office conversion handlers.
---

# Document Processing Skill

## Overview
Governs transformations between document formats (PDF, DOCX, XLSX, PPTX, PNG, JPG).

## Guidelines
* **Image to PDF:** Preserve aspect ratios and maintain DPI scaling without unnecessary compression artifacts.
* **PDF to Image:** Render vector pages to raster images using PyMuPDF at specified DPI (default 150/300 DPI).
* **Office Documents:** Check for local headless converters (LibreOffice CLI or COM automation on Windows). Never use browser rendering or screenshot hacks as conversion methods.
