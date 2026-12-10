/* Apache-2.0. The host owns approval, persistence, permissions and execution. */
(function () {
  "use strict";
  const validStates = new Set(["draft", "stale", "unavailable"]);
  function render(root, model, { onEdit } = {}) {
    const doc = root.ownerDocument;
    const node = (tag, text, className) => {
      const el = doc.createElement(tag);
      if (text !== undefined) el.textContent = text;
      if (className) el.className = className;
      return el;
    };
    const state = validStates.has(model?.state) ? model.state : "unavailable";
    const panel = node("div", undefined, "aria-decision");
    const title = node("h2", "Review the action");
    title.tabIndex = -1;
    panel.append(title);
    const message = {
      draft: "Draft · nothing has been submitted",
      stale: "Review expired · reload the current draft before continuing",
      unavailable: "Review unavailable · no details can be shown",
    }[state];
    panel.append(node("p", message, "aria-decision-state"));
    if (state === "draft") {
      const rows = node("dl");
      for (const [label, value] of [
        ["Action", model.action],
        ["Destination", model.destination],
        ["Consequence", model.consequence],
        ...((Array.isArray(model.details) ? model.details : []).map(item =>
          [item.label, item.value])),
      ]) {
        const row = node("div", undefined, "aria-decision-row");
        row.append(node("dt", label), node("dd", value));
        rows.append(row);
      }
      panel.append(rows);
      if (typeof onEdit === "function") {
        const edit = node("button", "Edit destination");
        edit.type = "button";
        edit.addEventListener("click", onEdit);
        panel.append(edit);
      }
    }
    root.replaceChildren(panel);
    return title;
  }
  globalThis.AriaDecisionReview = Object.freeze({ render });
})();
