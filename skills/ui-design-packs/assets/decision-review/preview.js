(function () {
  "use strict";
  const panel = document.getElementById("panel");
  const form = document.getElementById("edit");
  const destination = document.getElementById("destination");
  const states = [...document.querySelectorAll("#scenarios button")];
  const draft = {
    action: "Send one draft for review",
    destination: "Design team queue",
    consequence: "Reviewers can open the draft; no public link is created.",
    details: [{ label: "Note", value: "Check the revised navigation labels." }],
  };
  function show(state, focus = false) {
    form.hidden = true;
    panel.hidden = false;
    // Do not leave a detached editing view's value in a hidden input.
    destination.value = "";
    states.forEach(button => button.setAttribute("aria-pressed", String(state === button.dataset.state)));
    const heading = globalThis.AriaDecisionReview.render(panel, { ...draft, state }, {
      onEdit() {
        panel.hidden = true;
        form.hidden = false;
        destination.value = draft.destination;
        destination.focus();
      },
    });
    if (focus) heading.focus();
  }
  form.addEventListener("submit", event => {
    event.preventDefault();
    const edited = destination.value.trim();
    if (!edited) { destination.focus(); return; }
    draft.destination = edited;
    show("draft", true);
  });
  document.getElementById("cancel-edit").addEventListener("click", () => show("draft", true));
  states.forEach(button => button.addEventListener("click", () => show(button.dataset.state, true)));
  show("draft");
})();
