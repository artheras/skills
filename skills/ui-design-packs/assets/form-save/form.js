// SPDX-License-Identifier: Apache-2.0
(function (root) {
  "use strict";
  let mounts = 0;
  const difference = (left, right) => Object.keys(left).some(key => left[key] !== right[key]);
  function inspectFields(fields) {
    const used = new Set();
    for (const field of fields) {
      if (typeof field.id !== "string" || !/^[a-z][a-z0-9-]*$/i.test(field.id) ||
          used.has(field.id) || !["text", "email", "textarea"].includes(field.kind)) {
        throw new TypeError("Form fields require unique IDs and a supported kind");
      }
      used.add(field.id);
    }
  }
  function mount(container, model, hooks) {
    inspectFields(model.fields);
    if (typeof hooks?.onSave !== "function") throw new TypeError("An onSave handler is required");
    const doc = container.ownerDocument;
    const node = (tag, css, text) => {
      const n = doc.createElement(tag);
      if (css) n.className = css;
      if (text !== undefined) n.textContent = text;
      return n;
    };
    const idPrefix = "afs-" + (++mounts) + "-";
    const form = node("form", "afs");
    form.noValidate = true;
    form.setAttribute("aria-label", model.title);
    const summary = node("section", "afs-errors");
    summary.setAttribute("aria-label", "Fields that need attention");
    const group = node("div", "afs-fields");
    const live = node("div", "afs-feedback");
    const footer = node("div", "afs-footer");
    const dirtyLabel = node("p", "afs-dirty");
    const submit = node("button", "afs-save", "Save changes");
    submit.type = "submit";
    footer.append(dirtyLabel, submit);
    form.append(summary, group, live, footer);
    const registry = new Map();
    for (const field of model.fields) {
      const wrap = node("div", "afs-field");
      const label = node("label", "", field.label);
      const control = node(field.kind === "textarea" ? "textarea" : "input");
      control.id = idPrefix + "input-" + field.id;
      control.name = field.id;
      label.htmlFor = control.id;
      if (field.kind === "textarea") control.rows = 4;
      else control.type = field.kind;
      control.value = field.value ?? "";
      control.required = Boolean(field.required);
      const help = node("p", "afs-help", field.hint ?? "");
      help.id = idPrefix + "hint-" + field.id;
      help.hidden = !field.hint;
      const error = node("p", "afs-error");
      error.id = idPrefix + "error-" + field.id;
      error.hidden = true;
      control.setAttribute("aria-describedby", help.id);
      wrap.append(label);
      if (field.required) wrap.append(node("span", "afs-required", "Required"));
      wrap.append(control, help, error);
      group.append(wrap);
      registry.set(field.id, {field, control, help, error});
    }
    const values = () => Object.fromEntries(Array.from(registry, ([id, x]) => [id, x.control.value]));
    let baseline = values();
    let busy = false;
    let checking = false;
    let alive = true;
    let outcome = "idle";
    let previousDirty = false;
    const feedback = root.AriaMotionFeedback.mount(live);
    const labels = () => {
      const dirty = difference(values(), baseline);
      dirtyLabel.textContent = dirty ? "Unsaved changes" : "No unsaved changes";
      // This hook is advisory; it must not perform persistence.
      if (dirty !== previousDirty) {
        previousDirty = dirty;
        hooks.onDirtyChange?.(dirty);
      }
      submit.setAttribute("aria-disabled", String(!dirty || busy));
      return dirty;
    };
    function setOutcome(state, kind, message) {
      outcome = state;
      form.dataset.formState = state;
      feedback.set(kind, message);
      submit.textContent = state === "saving" ? "Saving…" : state === "failed" ? "Try saving again" : "Save changes";
    }
    function validate() {
      const invalid = [];
      for (const {field,control,help,error} of registry.values()) {
        const reason = field.required && !control.value.trim() ? "Enter " + field.label + "."
          : control.validity.typeMismatch ? "Enter an email address in name@example.com format." : "";
        error.textContent = reason;
        error.hidden = !reason;
        if (reason) {
          control.setAttribute("aria-invalid", "true");
          invalid.push({label:field.label, control});
        } else control.removeAttribute("aria-invalid");
        control.setAttribute("aria-describedby", reason ? help.id + " " + error.id : help.id);
      }
      summary.hidden = invalid.length === 0;
      if (invalid.length) {
        const list = node("ul");
        for (const {label,control} of invalid) {
          const item = node("li");
          const link = node("a", "", label);
          link.href = "#" + control.id;
          link.addEventListener("click", event => {
            event.preventDefault();
            control.focus();
          });
          item.append(link);
          list.append(item);
        }
        summary.replaceChildren(node("strong", "", "Check these fields"), list);
      } else summary.replaceChildren();
      return invalid;
    }
    form.addEventListener("input", () => {
      const invalid = checking ? validate() : [];
      if (outcome === "saved" || (outcome === "invalid" && !invalid.length)) setOutcome("idle", "idle", "Save when you’re ready.");
      labels();
    });
    form.addEventListener("submit", async event => {
      event.preventDefault();
      if (!alive || busy || !difference(values(), baseline)) return;
      checking = true;
      const invalid = validate();
      if (invalid.length) {
        setOutcome("invalid", "failed", "Correct the listed fields before saving.");
        invalid[0].control.focus();
        return;
      }
      const snapshot = Object.freeze(values());
      busy = true;
      setOutcome("saving", "working", "Saving this version. You can keep editing.");
      labels();
      let result;
      try { result = await hooks.onSave(snapshot); }
      catch { result = null; }
      if (!alive || form.parentNode !== container) return;
      busy = false;
      if (result?.status === "saved") {
        baseline = snapshot;
        setOutcome("saved", "complete", difference(values(), baseline)
          ? "Submitted version saved. Your newer edits are still unsaved."
          : "Your changes were saved.");
      } else {
        setOutcome("failed", "failed", "Changes were not saved. Your entries are still here.");
      }
      labels();
    });
    setOutcome("idle", "idle", "Save when you’re ready.");
    summary.hidden = true;
    labels();
    container.replaceChildren(form);
    return {
      isDirty: () => alive && difference(values(), baseline),
      destroy() {
        alive = false;
        form.remove();
      },
    };
  }
  root.AriaFormSave = {mount, inspectFields, difference};
})(globalThis);
