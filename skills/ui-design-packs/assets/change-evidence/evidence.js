/* Apache-2.0. Displays supplied evidence; never verifies, submits, or applies a change. */
(function () {
  "use strict";
  const labels = new Map([
    ["passed", "Passed"], ["failed", "Failed"], ["not_run", "Not run"], ["unavailable", "No evidence"],
  ]);
  const hasText = value => typeof value === "string" && Boolean(value.trim());
  function outcome(check) {
    if (check?.status === "not_run") return "not_run";
    if ((check?.status === "passed" || check?.status === "failed") && hasText(check.source)) return check.status;
    return "unavailable";
  }
  function validate(model) {
    if (model?.state === "unavailable") return [];
    if (model?.state !== "ready") return ["state"];
    const errors = [];
    if (!hasText(model.revision)) errors.push("revision");
    if (!Array.isArray(model.changes)) errors.push("changes");
    else model.changes.forEach((change, index) => {
      if (!hasText(change?.title)) errors.push("changes." + index + ".title");
      for (const key of ["before", "after"]) {
        if (change?.[key] !== undefined && typeof change[key] !== "string") errors.push("changes." + index + "." + key);
      }
    });
    if (!Array.isArray(model.checks)) errors.push("checks");
    else model.checks.forEach((check, index) => {
      if (!hasText(check?.title)) errors.push("checks." + index + ".title");
      if (!labels.has(check?.status)) errors.push("checks." + index + ".status");
      if (check?.detail !== undefined && typeof check.detail !== "string") errors.push("checks." + index + ".detail");
      if ((check?.status === "passed" || check?.status === "failed") && !hasText(check.source)) errors.push("checks." + index + ".source");
    });
    return errors;
  }
  function render(root, model) {
    const doc = root.ownerDocument;
    const el = (tag, text, cls) => {
      const node = doc.createElement(tag);
      if (text !== undefined) node.textContent = text;
      if (cls) node.className = cls;
      return node;
    };
    const panel = el("div", undefined, "aria-evidence");
    const title = el("h2", "Change & evidence");
    title.tabIndex = -1;
    panel.append(title);
    if (model?.state !== "ready" || validate(model).some(key => !/^checks[.][0-9]+[.]source$/.test(key))) {
      panel.append(el("p", "Evidence unavailable. No previous details are shown."));
      root.replaceChildren(panel);
      return title;
    }
    if (hasText(model.revision)) panel.append(el("p", "Revision: " + model.revision, "aria-evidence-revision"));
    panel.append(el("h3", "What changed"));
    const changes = Array.isArray(model.changes) ? model.changes : [];
    if (changes.length === 0) panel.append(el("p", "No change details supplied."));
    for (const change of changes) {
      const details = el("details");
      details.append(el("summary", change.title));
      const compare = el("div", undefined, "aria-evidence-compare");
      for (const [label, value] of [["Before", change.before], ["After", change.after]]) {
        const card = el("div", undefined, "aria-evidence-sample");
        card.append(el("strong", label), el("pre", hasText(value) ? value : "Not supplied"));
        compare.append(card);
      }
      details.append(compare);
      panel.append(details);
    }
    panel.append(el("h3", "Verification checks"));
    const checks = Array.isArray(model.checks) ? model.checks : [];
    if (checks.length === 0) panel.append(el("p", "No checks recorded."));
    for (const check of checks) {
      const status = outcome(check);
      const details = el("details", undefined, "aria-evidence-check");
      details.dataset.status = status;
      const summary = el("summary");
      summary.append(el("span", check.title), el("span", labels.get(status), "aria-evidence-status"));
      details.append(summary);
      if (status === "passed" || status === "failed") {
        details.append(el("p", "Source: " + check.source, "aria-evidence-source"));
      }
      if (hasText(check.detail)) details.append(el("p", check.detail));
      else if (status === "unavailable") details.append(el("p", "No usable verification record was supplied."));
      else if (status === "not_run") details.append(el("p", "No check has run for this revision."));
      panel.append(details);
    }
    root.replaceChildren(panel);
    return title;
  }
  globalThis.AriaChangeEvidence = Object.freeze({ outcome, validate, render });
})();
