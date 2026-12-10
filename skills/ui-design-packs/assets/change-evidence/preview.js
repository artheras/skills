(function () {
  "use strict";
  const { transition, snapshot } = globalThis.AriaEvidenceFixture;
  const progress = document.getElementById("progress");
  const evidence = document.getElementById("evidence");
  const review = document.getElementById("review");
  const next = document.getElementById("next");
  const announcement = document.getElementById("announcement");
  let stage = "failed";
  function move(event, id) {
    const changed = transition(stage, event, id);
    if (changed === stage) return;
    stage = changed;
    const heading = paint();
    heading.focus();
    announcement.textContent = {
      running: "Only the label check is retrying.",
      reviewable: "Sample label check passed. VoiceOver is still not run.",
      handoff: "Handoff is open for review. Nothing has been submitted.",
    }[stage];
  }
  function paint() {
    const model = snapshot(stage);
    const progressHeading = AriaTaskProgress.render(progress, model.steps, { onRetry: id => move("retry", id) });
    const evidenceHeading = AriaChangeEvidence.render(evidence, model.evidence);
    next.hidden = stage !== "running" && stage !== "reviewable";
    next.textContent = stage === "running" ? "Record sample test result" : "Review sample handoff";
    if (stage !== "handoff") { review.replaceChildren(); return stage === "reviewable" ? evidenceHeading : progressHeading; }
    return AriaDecisionReview.render(review, {
      state: "draft", action: "Hand off the draft action label", destination: "Sample design review queue",
      consequence: "This is a review only. No draft is sent from the preview.",
      details: [
        { label: "Revision", value: model.evidence.revision },
        { label: "Passed", value: "Action label test, attempt 2" },
        { label: "Still not run", value: "VoiceOver review on a real device" },
      ],
    });
  }
  next.addEventListener("click", () => move(stage === "running" ? "record" : "review"));
  document.getElementById("reset").addEventListener("click", () => {
    stage = "failed";
    paint().focus();
    announcement.textContent = "Sample reset. Nothing was submitted.";
  });
  paint();
})();
