---
name: spreadsheet-modeling
description: >-
  Trigger this skill when the user asks to build, audit, or reconcile Excel (.xlsx) workbooks,
  financial models, or 3PL logistics billing sheets requiring live formulas and Audit_Provenance metadata.
  Do NOT trigger for plain CSV dumps or non-spreadsheet code edits.
---

# Institutional Spreadsheet Modeling & Reconciliation

Enforces audit-grade Excel workbook standards for financial modeling and 3PL logistics reconciliation.

## When this matters

- "Build a DCF valuation workbook in Excel with live formulas."
- "Reconcile this month's 3PL invoice against shipment exports into an `.xlsx` audit pack."
- "Check this workbook for hardcoded outputs or `#DIV/0!` errors."

## Workflow — order matters

1. **Live Formulas Over Static Numbers**: Use real Excel formulas (`=SUM(...)`, `=IF(...)`, cross-sheet `'Assumptions'!B3`) rather than hardcoded calculated outputs.
2. **Color Coding**: Hardcoded numeric inputs in Blue (`role: "input"`), same-sheet formulas in Black (`role: "formula"`), and cross-sheet links in Green (`role: "link"`).
3. **Zero Formula Errors**: Guard potential zero denominators (`=IF(B2=0,0,C2/B2)`); never ship `#REF!`, `#DIV/0!`, `#VALUE!`, or `#NAME?`.
4. **Audit Provenance & Tenancy**: Include an `Audit_Provenance` tab or metadata block (`source`, `as_of`, `owner_id`, `assumptions`, `limitations`) and never mix multiple clients' or shippers' data.

## Bundled resources

- None. Works with Aria Code's native `.xlsx` exporter or `arthera-doc-studio` MCP when connected.
