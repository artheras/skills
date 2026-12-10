(function () {
  "use strict";
  const { transition, snapshot } = globalThis.AriaEvidenceFixture;
  const evidence = document.getElementById("evidence");
  const progress = document.getElementById("progress");
  const handoff = document.getElementById("handoff");
  const next = document.getElementById("next");
  const status = document.getElementById("status");
  let stage = "reviewable";
  function move(event, id) {
    const updated = transition(stage, event, id);
    if (updated !== stage) { stage = updated; paint()?.focus(); }
  }
  function paint() {
    const model = snapshot(stage);
    next.hidden = stage !== "running" && stage !== "reviewable";
    next.textContent = stage === "running" ? "Record sample result" : "Open handoff review";
    status.textContent = {
      failed: "Label check failed · VoiceOver not run",
      running: "Retrying one check · earlier work unchanged",
      reviewable: "Label check passed · VoiceOver not run",
      handoff: "Draft handoff · nothing submitted",
    }[stage];
    const evidenceHeading = AriaChangeEvidence.render(evidence, model.evidence);
    evidence.querySelector("details").open = true;
    const progressHeading = AriaTaskProgress.render(progress, model.steps, { onRetry: id => move("retry", id) });
    if (stage === "handoff") {
      return AriaDecisionReview.render(handoff, {
        state: "draft", action: "Hand off the revised button copy", destination: "Sample design review queue",
        consequence: "Reviewers would see the copy change and its remaining check.",
        details: [{ label: "Still not run", value: "VoiceOver on a real device" }],
      });
    }
    const hint = document.createElement("p");
    hint.className = "empty-review";
    hint.textContent = stage === "reviewable" ? "Handoff preview is ready. Nothing is submitted." : "Handoff preview is locked until the sample check passes.";
    handoff.replaceChildren(hint);
    return stage === "reviewable" ? evidenceHeading : progressHeading;
  }
  next.addEventListener("click", () => move(stage === "running" ? "record" : "review"));
  document.getElementById("reset").addEventListener("click", () => { stage = "failed"; paint().focus(); });
  paint();
})();
