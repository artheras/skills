/* Original synthetic data. No file is read, changed, tested or submitted by the preview. */
(function () {
  "use strict";
  function transition(stage, event, id) {
    if (stage === "failed" && event === "retry" && id === "check") return "running";
    if (stage === "running" && event === "record") return "reviewable";
    if (stage === "reviewable" && event === "review") return "handoff";
    return stage;
  }
  function snapshot(stage) {
    const recorded = stage === "reviewable" || stage === "handoff";
    const failed = stage === "failed";
    return {
      stage,
      evidence: {
        state: "ready", revision: "sample-r2",
        changes: [{ title: "Rename the ambiguous draft action", before: 'button.label = "Continue"', after: 'button.label = "Review the draft"' }],
        checks: [
          { title: "Action label test", status: recorded ? "passed" : failed ? "failed" : "not_run",
            source: recorded ? "Synthetic fixture · attempt 2 · sample-r2" : failed ? "Synthetic fixture · attempt 1 · sample-r2" : "",
            detail: recorded ? "The expected “Review the draft” label appears in the sample result." : failed ? "The first sample still showed “Continue”." : "Retry in progress; the new attempt has no recorded result yet." },
          { title: "VoiceOver review on a real device", status: "not_run", detail: "No device or assistive technology was used by this offline sample." },
        ],
      },
      steps: [
        { id: "load", title: "Prepare the sample change", status: "verified", detail: "The sample input is unchanged." },
        { id: "check", title: "Check the action label", status: recorded ? "verified" : stage, canRetry: failed, detail: recorded ? "Attempt 2 evidence is recorded." : failed ? "Sample label check failed." : "Only the label check is retried." },
      ],
    };
  }
  globalThis.AriaEvidenceFixture = Object.freeze({ transition, snapshot });
})();
