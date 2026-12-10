# Reuse the Research Workbench review panel

Copy `pack.css` and `review-panel.js` into your frontend, or translate the
markup into the project's framework using the same states and CSS roles.
The preview controller, its controls, and its synthetic data are not required.

```html
<link rel="stylesheet" href="pack.css">
<section class="pack-workbench" data-theme="light">
  <h1>Claims review</h1>
  <div id="my-review"></div>
</section>
<script src="review-panel.js"></script>
```

Call `AriaReviewPanel.render(element, model)` from your existing application
code, not from a second permission or data-fetching layer. Set the wrapper's
`data-theme` from the host theme (light or dark), and map the pack's custom
properties to existing semantic tokens where possible. Keep text and badge
colors paired with their backgrounds. The panel replaces only its mount point,
so pass a dedicated child rather than a container with other app controls.

- `{state: "ready", rows: [...]}` requires at least one row. Each row uses
  `label` (string), `status` (one of `matches`, `difference`,
  `not_verifiable`, `invalid_claim`), and optional display strings
  `reported`, `source`, `evidence`, `delta` (signed and unit-labelled),
  and `sourceUrl` (absolute HTTPS). Optional `sourceReference` takes
  display strings `label`, `filedOn` and `location`; never invent missing
  fields. This is provenance supplied by the host, not independent verification. The first supplied difference is featured
  with a shortcut to its evidence; within each outcome, input order is kept.
  Convert values and units upstream; this component never calculates claims.
- For `loading`, `empty`, `error`, `forbidden` or `approval-required`, pass
  only `state`. The panel removes prior review rows and source links. Drop
  any cached results at the app layer when permissions or project scope
  change; removing UI is not access control.
- Loading is not an empty result, a mismatch is not missing evidence, and
  an approval indicator is not an authorization. Leave retry, source
  authorization, approval and navigation to the host app. Nothing is
  fetched automatically; an optional source opens only when clicked.
- All row strings are rendered as text. Supply only links the active user
  may open; the panel accepts HTTPS without credentials, not raw markup.

Example: call `AriaReviewPanel.render(document.querySelector("#my-review"),
{state: "ready", rows: [{label: "Gross margin", reported: "47.00%",
source: "46.21%", status: "difference", evidence: "Sample filing, p. 12"}]})`.


## Presentation

Pass `presentation: "terminal"` (default) for a working queue or
`presentation: "brief"` for a reading and print view. Both use the same
`rows`, source links and states. Choose based on the task, not the viewport or
theme. The [art direction guide](art-direction.md) explains how to adapt and review each.
