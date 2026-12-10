/* Apache-2.0 — display only. Execution, approval and retry deduplication belong to the host. */
(function () {
  "use strict";
  const labels = new Map([
    ["queued", "Queued"], ["running", "In progress"], ["failed", "Failed"],
    ["unverified", "Not verified"], ["verified", "Verified"], ["unknown", "Status unknown"],
  ]);
  function render(root, steps, { variant, onRetry, retryPending = false } = {}) {
    const doc = root.ownerDocument;
    const make = (tag, text, className) => {
      const element = doc.createElement(tag);
      if (text !== undefined) element.textContent = text;
      if (className) element.className = className;
      return element;
    };
    const panel = make("div", undefined, "aria-progress");
    panel.dataset.variant = variant === "brief" ? "brief" : "compact";
    const heading = make("h2", "Task progress");
    heading.tabIndex = -1;
    panel.append(heading);
    if (!Array.isArray(steps) || steps.length === 0) {
      panel.append(make("p", "No steps to show."));
      root.replaceChildren(panel);
      return heading;
    }
    const ids = new Set();
    const list = make("ol", undefined, "aria-progress-list");
    for (const step of steps) {
      if (typeof step?.id !== "string" || !step.id || ids.has(step.id)) {
        throw new TypeError("Each task step needs a distinct ID");
      }
      ids.add(step.id);
      const status = labels.has(step.status) ? step.status : "unknown";
      const row = make("li", undefined, "aria-progress-step");
      row.dataset.status = status;
      const title = make("h3", step.title);
      const label = make("p", labels.get(status), "aria-progress-label");
      const body = make("div", undefined, "aria-progress-body");
      body.append(title);
      if (step.detail) body.append(make("p", step.detail, "aria-progress-detail"));
      row.append(body, label);
      if (status === "failed" && step.canRetry === true && typeof onRetry === "function") {
        const retry = make("button", "Retry this step", "aria-progress-retry");
        retry.type = "button";
        retry.disabled = retryPending;
        retry.setAttribute("aria-label", "Retry step: " + step.title);
        retry.addEventListener("click", () => {
          if (retry.disabled) return;
          // Suppress double-clicks while the host handles the request.
          retry.disabled = true;
          onRetry(step.id);
        });
        row.append(retry);
      }
      list.append(row);
    }
    panel.append(list);
    root.replaceChildren(panel);
    return heading;
  }
  globalThis.AriaTaskProgress = Object.freeze({ render });
})();
