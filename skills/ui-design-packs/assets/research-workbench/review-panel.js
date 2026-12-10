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
    function addEvidence(container, row) {
      if (row.sourceReference && typeof row.sourceReference === "object") {
        const metadata = el("dl", undefined, "review-source-reference");
        for (const [key, label] of [["label", "Source"], ["filedOn", "Filed"], ["location", "Location"]]) {
          const value = row.sourceReference[key];
          if (typeof value !== "string" || !value.trim()) continue;
          const field = el("div");
          field.append(el("dt", label), el("dd", value));
          metadata.append(field);
        }
        if (metadata.childElementCount) container.append(metadata);
      }
      container.append(el("p", row.evidence || "No source note was supplied.", "review-source-note"));
      const href = sourceLink(row.sourceUrl);
      if (!href) return;
      const anchor = el("a", "Open original source");
      anchor.href = href;
      anchor.target = "_blank";
      anchor.rel = "noopener noreferrer";
      container.append(anchor);
    }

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

    const groups = ["difference", "not_verifiable", "invalid_claim", "matches"].map(
      status => rows.filter(row => row.status === status)
    );
    if (model.presentation === "brief") {
      const brief = el("article", undefined, "review-brief");
      const lead = el("header", undefined, "brief-lead");
      const first = groups[0][0];
      lead.append(
        el("p", "01 / Key finding", "review-kicker"),
        el("h2", first ? first.label : "No confirmed differences in this review"),
      );
      if (first) {
        const comparison = el("p", undefined, "brief-comparison");
        comparison.append(
          doc.createTextNode("Reported "), el("strong", first.reported ?? "Not supplied"),
          doc.createTextNode(" · Source "), el("strong", first.source ?? "Not supplied")
        );
        if (typeof first.delta === "string" && first.delta.trim()) {
          comparison.append(doc.createTextNode(" · Difference "), el("strong", first.delta));
        }
        lead.append(comparison);
      }
      lead.append(el("p", [
        rows.length + " reviewed",
        groups[0].length + " with differences",
        groups[1].length + " need evidence",
        groups[2].length + " invalid"
      ].join(" · "), "brief-summary"));
      brief.append(lead, el("h3", "02 / Evidence and exceptions", "review-kicker"));
      const notes = el("ol", undefined, "brief-notes");
      for (const row of groups.flat()) {
        const item = el("li");
        const [title, variant] = outcomes[row.status];
        const heading = el("div", undefined, "brief-note-title");
        heading.append(el("h4", row.label), el("span", title, "status " + variant));
        item.append(heading, el("p", "Reported: " + (row.reported ?? "Not supplied")
          + " · Source: " + (row.source ?? "Not supplied"), "brief-values"));
        const evidence = el("div", undefined, "brief-evidence");
        addEvidence(evidence, row);
        item.append(evidence);
        notes.append(item);
      }
      brief.append(notes);
      root.replaceChildren(brief);
      return;
    }
    if (model.presentation !== undefined && model.presentation !== "terminal") {
      throw new TypeError("Unknown review presentation");
    }
    const overview = el("section", undefined, "review-totals");
    overview.setAttribute("aria-label", "Review summary");
    for (const [total, label] of [
      [rows.length, "reviewed"],
      [groups[0].length, "with differences"],
      [groups[1].length, "need evidence"],
    ]) {
      const stat = el("p");
      stat.append(el("strong", String(total)), doc.createTextNode(" " + label));
      overview.append(stat);
    }

    panel.append(el("h2", "Review queue"));
    const queue = el("ul", undefined, "review-queue");
    queue.setAttribute("role", "list");
    let firstDifference;
    for (const row of groups.flat()) {
      const [title, variant] = outcomes[row.status];
      const disclosure = el("details", undefined, "review-row");
      const summary = el("summary", undefined, "review-row-summary");
      const values = el("span", undefined, "review-values");
      for (const [field, value] of [["Reported", row.reported], ["Source", row.source]]) {
        const pair = el("span");
        pair.append(el("span", field, "review-value-label"), el("span", value ?? "Not supplied", "review-value"));
        values.append(pair);
      }
      const heading = el("span", row.label, "review-label");
      const outcome = el("span", title, "status " + variant);
      summary.append(heading, values, outcome);
      const note = el("div", undefined, "review-row-note");
      note.append(el("p", "Evidence", "review-kicker"));
      addEvidence(note, row);
      disclosure.append(summary, note);
      const item = el("li");
      item.append(disclosure);
      queue.append(item);
      if (!firstDifference && row.status === "difference") {
        firstDifference = {row, disclosure, summary};
      }
    }
    panel.append(queue);

    if (!firstDifference) {
      root.replaceChildren(overview, panel);
      return;
    }
    const {row, disclosure, summary} = firstDifference;
    const priority = el("section", undefined, "review-priority");
    const focus = el("div", undefined, "review-priority-copy");
    focus.append(
      el("p", groups[0].length === 1 ? "Priority difference" : "First difference to review", "review-kicker"),
      el("h2", row.label)
    );
    const values = el("dl", undefined, "review-comparison");
    const columns = [["Reported", row.reported ?? "Not supplied"], ["Source", row.source ?? "Not supplied"]];
    if (typeof row.delta === "string" && row.delta.trim()) columns.push(["Difference", row.delta]);
    for (const [label, value] of columns) {
      const cell = el("div", undefined, label === "Difference" ? "review-delta" : undefined);
      cell.append(el("dt", label), el("dd", value));
      values.append(cell);
    }
    focus.append(values);
    const actions = el("div", undefined, "review-priority-action");
    const open = el("button", "Inspect evidence", "review-inspect");
    open.type = "button";
    open.addEventListener("click", () => {
      disclosure.open = true;
      summary.focus();
      summary.scrollIntoView({block: "nearest"});
    });
    actions.append(open);
    priority.append(focus, actions);
    root.replaceChildren(priority, overview, panel);
  }

  globalThis.AriaReviewPanel = Object.freeze({render});
})();
