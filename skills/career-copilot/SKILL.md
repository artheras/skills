---
name: career-copilot
description: >-
  Trigger this skill when the user asks to parse a resume, match a job description (JD),
  generate tailored application DOCX packs, or track job applications via arthera-career.
  Do NOT trigger for general software engineering or unrelated writing tasks.
---

# Career Copilot Workflow

Honest, deterministic job-search and application workflow powered by `arthera-career` and optional `arthera-doc-studio` visual QA.

## When this matters

- "Parse my resume and score it against this JD."
- "Prepare a tailored application pack and track the submission."
- "Ingest matching roles from configured job feeds."

## Workflow — order matters

1. **Ingest & Parse**: Use `career_ingest_jobs` for job feeds and `career_parse_resume` on the user's actual resume (never fabricate skills, metrics, or dates).
2. **Match & Tailor**: Call `career_match_jd` for deterministic skill-gap analysis, then `career_prepare_application_pack` for tailored `.docx` deliverables.
3. **Visual QA & Track**: Inspect generated `.docx` pages via `doc_render_visual_qa` when `arthera-doc-studio` is available, and track applications via `career_track_application`.

## Bundled resources

- None. Relies on the external `arthera-career` MCP server (and optionally `arthera-doc-studio` for visual QA).
