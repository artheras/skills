/* Apache-2.0 — self-contained, presentation-only. No network or app actions. */
(() => {
  "use strict";

  const states = {
    loading: ["Loading review", "Waiting for the existing review run to return results."],
    empty: ["No claims to review", "Add a claims file or change the current selection."],
    error: ["Review could not load", "Retry from your project. No result is available for this attempt."],
    forbidden: ["Access required", "Ask the project owner for access. Results are not shown here."],
    "approval-required": ["Awaiting approval", "Review the pending request using your project's approval controls. Nothing has been approved here."],
  };
  const outcomes = {
    matches: ["Matched", "matched"],
    difference: ["Difference", "exception"],
    not_verifiable: ["Needs evidence", "pending"],
    invalid_claim: ["Invalid claim", "invalid"],
  };

  function sourceLink(value) {
    if (typeof value !== "string") return null;
    try {
      const url = new URL(value);
      return url.protocol === "https:" && !url.username && !url.password ? url.href : null;
    } catch {
      return null;
    }
  }

  function render(root, model) {
    const doc = root.ownerDocument;
    const el = (tag, text, classes) => {
      const node = doc.createElement(tag);
      if (text !== undefined) node.textContent = text;
      if (classes) node.className = classes;
      return node;
    };
    const panel = el("section", undefined, "sheet review-panel");
    if (model.state !== "ready") {
      if (!Object.hasOwn(states, model.state)) throw new TypeError("Unknown review state");
      const [title, message] = states[model.state];
      panel.classList.add("review-notice");
      panel.append(el("p", "Review status", "eyebrow"), el("h2", title), el("p", message));
      // Replace rather than hide previous rows, especially on permission loss.
      root.replaceChildren(panel);
      return;
    }

    const rows = model.rows;
    if (!Array.isArray(rows) || rows.length === 0 || !rows.every(
      row => row && Object.hasOwn(outcomes, row.status) && typeof row.label === "string"
    )) throw new TypeError("Ready review requires rows with known claim statuses");

    const overview = el("section", undefined, "overview");
    overview.setAttribute("aria-label", "Review summary");
    for (const [label, total] of [
      ["Claims reviewed", rows.length],
      ["Differences", rows.filter(row => row.status === "difference").length],
      ["Need evidence", rows.filter(row => row.status === "not_verifiable").length],
    ]) {
      const card = el("p", undefined);
      card.append(el("strong", String(total)), doc.createTextNode(label));
      overview.append(card);
    }

    panel.append(el("h2", "Claims and evidence"));
    const region = el("div", undefined, "table-scroll");
    region.setAttribute("role", "region");
    region.setAttribute("aria-label", "Review claims");
    region.tabIndex = 0;
    const table = el("table");
    const head = table.createTHead().insertRow();
    for (const heading of ["Claim", "Reported", "Source", "Status"]) {
      const th = el("th", heading);
      th.scope = "col";
      head.append(th);
    }
    const tbody = table.createTBody();
    const evidence = el("div", undefined, "review-evidence");
    evidence.append(el("h3", "Source notes"));
    for (const row of rows) {
      const tr = tbody.insertRow();
      const label = el("th", row.label);
      label.scope = "row";
      const [title, variant] = outcomes[row.status];
      const outcome = el("td");
      outcome.append(el("span", title, "status " + variant));
      tr.append(label, el("td", row.reported ?? "Not supplied"), el("td", row.source ?? "Not supplied"), outcome);

      const note = el("details");
      note.append(el("summary", row.label), el("p", row.evidence || "No source note was supplied."));
      const href = sourceLink(row.sourceUrl);
      if (href) {
        const anchor = el("a", "Open original source");
        anchor.href = href;
        anchor.target = "_blank";
        anchor.rel = "noopener noreferrer";
        note.append(anchor);
      }
      evidence.append(note);
    }
    region.append(table);
    panel.append(region, evidence);
    root.replaceChildren(overview, panel);
  }

  globalThis.AriaReviewPanel = Object.freeze({render});
})();
