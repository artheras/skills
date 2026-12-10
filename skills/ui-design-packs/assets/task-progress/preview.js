(function () {
  "use strict";
  const { currentSteps, transition } = globalThis.AriaProgressFixture;
  const root = document.getElementById("steps");
  const advance = document.getElementById("advance");
  const switchview = document.getElementById("switch");
  const status = document.getElementById("announcement");
  let stage = 0;
  let variant = "compact";
  function repaint(focus) {
    advance.hidden = stage !== 1 && stage !== 2;
    advance.textContent = stage === 1 ? "Simulate a result" : "Simulate verification";
    const heading = globalThis.AriaTaskProgress.render(root, currentSteps(stage), {
      variant,
      onRetry(id) {
        stage = transition(stage, "retry", id);
        repaint(true);
      },
    });
    if (focus) {
      heading.focus();
      status.textContent = [
        "Sample reset: checks failed.", "Retrying only the failed sample checks.",
        "The retry produced a result that is not verified.", "Sample checks verified. Other steps unchanged.",
      ][stage];
    }
  }
  advance.addEventListener("click", () => {
    stage = transition(stage, stage === 1 ? "result" : "verify", "check");
    repaint(true);
  });
  switchview.addEventListener("click", () => {
    variant = variant === "compact" ? "brief" : "compact";
    switchview.setAttribute("aria-pressed", String(variant === "brief"));
    repaint(false);
  });
  document.getElementById("reset").addEventListener("click", () => {
    stage = 0;
    repaint(true);
  });
  repaint(false);
})();
