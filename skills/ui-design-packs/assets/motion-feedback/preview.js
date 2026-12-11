// SPDX-License-Identifier: Apache-2.0
"use strict";
const $ = id => document.getElementById(id);
const feedback = AriaMotionFeedback.mount($("feedback"));
const start = $("start");
const media = matchMedia("(prefers-reduced-motion: reduce)");
let active = false;
let reducedHere = false;
let showHandoff = false;
const updateMotionLabel = () => {
  $("main").classList.toggle("am-static", reducedHere);
  $("reduce").setAttribute("aria-pressed", String(reducedHere));
  $("motion-status").textContent = media.matches
    ? "Reduced by your system setting"
    : reducedHere ? "Reduced in this preview" : "Follows your system setting";
};
$("reduce").addEventListener("click", () => { reducedHere = !reducedHere; updateMotionLabel(); });
media.addEventListener("change", updateMotionLabel);
updateMotionLabel();
feedback.set("idle", "Run an offline sample to preview the status changes.");
start.addEventListener("click", () => {
  if (active) return;
  active = true;
  const fail = $("failure").checked;
  start.setAttribute("aria-disabled", "true");
  feedback.set("working", "Checking the sample field labels.");
  setTimeout(() => {
    feedback.set(fail ? "failed" : "complete", fail
      ? "One sample label is missing. Review it before trying again."
      : "All three sample labels are present. No data was sent.");
    start.textContent = fail ? "Try sample again" : "Run sample again";
    start.removeAttribute("aria-disabled");
    active = false;
  }, 1400);
});
$("switch").addEventListener("click", () => {
  showHandoff = !showHandoff;
  const paragraph = document.createElement("p");
  paragraph.className = "am-enter";
  paragraph.textContent = showHandoff
    ? "Handoff: one reviewer can check the label against the fixture."
    : "Summary: review labels before sharing the draft.";
  $("note").replaceChildren(paragraph);
  $("switch").textContent = showHandoff ? "Show summary" : "Show handoff note";
});
