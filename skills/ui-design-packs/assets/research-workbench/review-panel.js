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

    const groups = ["difference", "not_verifiable", "invalid_claim", "matches"].map(
      status => rows.filter(row => row.status === status)
    );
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
      note.append(el("p", "Evidence", "review-kicker"), el("p", row.evidence || "No source note was supplied."));
      const href = sourceLink(row.sourceUrl);
      if (href) {
        const anchor = el("a", "Open original source");
        anchor.href = href;
        anchor.target = "_blank";
        anchor.rel = "noopener noreferrer";
        note.append(anchor);
      }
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
    const values = el("p", undefined, "review-priority-values");
    values.append(
      doc.createTextNode("Reported "), el("strong", row.reported ?? "Not supplied"),
      doc.createTextNode(" · Source "), el("strong", row.source ?? "Not supplied")
    );
    focus.append(values);
    const actions = el("div", undefined, "review-priority-action");
    if (typeof row.delta === "string" && row.delta.trim()) {
      actions.append(el("p", row.delta, "review-delta"));
    }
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
