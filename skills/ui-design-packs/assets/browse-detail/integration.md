# Browse & Detail

Use for a **bounded, already-authorized list** with local search, one category filter, and read-only item details. Use your existing backend search and pagination for a large or server-scoped collection. No records are fetched, stored, or modified by this component.

- Load `browse.css` and `browse.js`, then call `AriaBrowseDetail.mount(container, model, {firstUse, noMatch})`. Pass the two packaged SVG URLs explicitly so the component does not rely on the host's folder structure. See `../contracts.d.ts` and `preview.js`.
- Give each row a unique stable ID. Use localized labels and categories as appropriate; stable unique categories should match the list's filters exactly. Search covers title, subtitle, code and category, not the hidden detail body. Plain text fields are rendered as text, not HTML.
- Map only the scoped `--abd-*` tokens to your theme. Contrast-test your combinations. On narrow screens the same details replace the list; use Back or Escape to return to the same row, active filters and scroll position.
- A genuinely empty collection uses **first use**; a filter that removes all existing rows uses **no matches** with a reset action. Never map forbidden, failed or loading responses to an empty array. The host should present those states before mounting and clear all stale content when access is revoked.
- Preview the project board and editorial resource library. Both are synthetic offline fixtures and use the same component; only the supplied content and theme change. SVGs are original Apache-2.0 decorative assets with empty alternative text, beside the real explanation. They are optional in a host design; avoid illustrations when text alone is clearer.

Acceptance: try keyboard open → return, an empty search, an actual empty collection, and a long title at narrow width. Verify the correct distinction between no results and no data.
