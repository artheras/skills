---
name: ui-design-packs
description: Browse, select, and apply reusable UI design packs to a user's project. Use when the user wants to preview a design direction or restyle an existing app, website, or report with bundled layouts and styles. Use ui-design-system instead when the task is extracting or enforcing existing design tokens.
---

# UI Design Packs

1. Discover local packs with `aria-skills run ui-design-packs design_packs.py -- list`. Open the returned gallery for a rendered comparison and offer a shortlist appropriate to the requested surface. Do not interpret discovery as approval to apply a pack.
2. After the user picks a direction, resolve its exact ID and target with `aria-skills run ui-design-packs design_packs.py -- resolve research-workbench --target web`. If the packaged CLI isn't available, invoke the helper under this skill's `scripts/` directory. The JSON points to HTML and CSS resources, their license, and the pack version. Discovery is local and does not modify the project. For Research Workbench, the resolved `component` and `integration_guide` give you a reusable review panel and its data contract. Use its resolved `art_direction` rules to show the same data in both directions when the user has not chosen, and explain which better fits the task. Preserve the difference between an actual discrepancy, missing evidence, an invalid claim, and inaccessible results.
3. Inventory the user's brand tokens, content, component states, and interactions before adapting. Use the pack CSS and semantic HTML as implementation resources, not just inspiration. Keep the user's existing logo, palette by default, routes, data, permissions, and interaction handlers. Map the pack's CSS variables to their existing tokens rather than introducing a second competing theme. Do not copy sample numbers, organization names, or claims into their project.
4. Preview the actual patch with the same data before and after, including a narrow viewport and the main interaction. Report what you verified, what would change, and anything you could not verify. Only apply changes within the user's authorized scope; no automatic publishing.

Web packs supply scoped CSS and reference markup for adaptation into the user's existing stack; they do not include framework-specific components. The report pack supplies editable HTML and print CSS, not DOCX, XLSX, or a native app template. For native UI, use the gallery only as a visual reference and implement with the project's existing native components; do not claim native pack support.
