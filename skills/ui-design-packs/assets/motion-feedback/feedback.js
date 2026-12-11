// SPDX-License-Identifier: Apache-2.0
(function (root) {
  "use strict";
  const labels = Object.freeze({
    idle: "Ready to start",
    working: "In progress",
    complete: "Complete",
    failed: "Needs attention",
  });
  function labelFor(state) {
    if (!Object.hasOwn(labels, state)) throw new TypeError("Unknown feedback state");
    return labels[state];
  }
  function mount(container) {
    const doc = container.ownerDocument;
    const box = doc.createElement("div");
    box.className = "am-feedback";
    box.setAttribute("role", "status");
    box.setAttribute("aria-atomic", "true");
    const marker = doc.createElement("span");
    marker.className = "am-marker";
    marker.setAttribute("aria-hidden", "true");
    const copy = doc.createElement("div");
    const label = doc.createElement("strong");
    const detail = doc.createElement("p");
    copy.append(label, detail);
    box.append(marker, copy);
    container.replaceChildren(box);
    let current = null;
    let previousDetail = null;
    const set = (state, text = "") => {
      const next = labelFor(state);
      if (typeof text !== "string") throw new TypeError("Feedback detail must be text");
      if (state !== current) {
        box.dataset.state = state;
        label.textContent = next;
        current = state;
      }
      if (text !== previousDetail) {
        detail.textContent = text;
        detail.hidden = !text;
        previousDetail = text;
      }
    };
    set("idle");
    return {set};
  }
  root.AriaMotionFeedback = {labelFor, mount};
})(globalThis);
