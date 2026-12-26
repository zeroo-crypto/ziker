---
name: pdf-engine
description: Deterministic local PDF manipulation using PyMuPDF (fitz) and pypdf. Covers merge, split, compress, watermark, rotate, reorder, delete, and metadata extraction.
---

# PDF Engine Skill

## Overview
This skill governs all deterministic manipulations of PDF documents in the ZEROo ecosystem. It strictly forbids direct binary hacking or ad-hoc string alterations.

## Tool Contracts
1. **Merge:** Combines multiple source PDFs in the exact order requested. Post-condition: output page count equals the sum of input page counts.
2. **Split:** Extracts specified page numbers or page ranges into individual PDF files.
3. **Compress:** Applies stream optimization and image downsampling via PyMuPDF. If compressed output size exceeds original, retains original and flags event.
4. **Watermark / Numbering:** Layers text or stamp overlays onto existing page trees without rasterizing vector text layers.
5. **Rotation & Reordering:** Updates PDF page transformation matrices deterministically.
