---
name: document-studio
description: >-
  Trigger this skill when the user wants high-fidelity Office deliverables (.xlsx, .pptx, .docx)
  with LibreOffice formula auditing and Poppler visual page QA via arthera-doc-studio.
  Do NOT trigger for plain Markdown drafts or raw code editing.
---

# Document Studio Workflow

Generate, render, inspect, and fix high-fidelity `.xlsx`, `.pptx`, and `.docx` deliverables using `arthera-doc-studio`.

## When this matters

- "Generate a board-ready PPTX deck and visually inspect every slide."
- "Fill this DOCX template with live figures and verify there is no clipping or overflow."
- "Build an institutional XLSX workbook and audit all formula cells via LibreOffice."

## Workflow — order matters

1. **Check Capabilities**: Call `doc_studio_capabilities` to confirm `soffice` (LibreOffice) and `pdftoppm` availability.
2. **Generate**: Use `doc_build_xlsx` (live formulas + `Audit_Provenance`), `doc_build_pptx` (preset themes, KPI cards, tables, charts), or `doc_build_docx` (reports or `{{placeholder}}` template fill).
3. **Visual QA**: Call `doc_render_visual_qa` to convert to PDF and render page PNGs, inspect pages for clipping, overlap, or truncated text, and fix before final delivery.

## Bundled resources

- None. Relies on the external `arthera-doc-studio` MCP server for Tier-2 rendering and visual QA.
