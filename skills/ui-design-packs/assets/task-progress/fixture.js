/* Original synthetic fixture. No external requests, timers, files or credentials. */
(function () {
  "use strict";
  const stages = [
    { status: "failed", detail: "The sample run did not finish. Only this step can retry.", canRetry: true },
    { status: "running", detail: "Retry attempt 2. Other steps are unchanged." },
    { status: "unverified", detail: "A result exists, but the sample checks have not been reviewed." },
    { status: "verified", detail: "Sample checks reviewed. Nothing ran outside this preview." },
  ];
  const preserved = [
    { id: "load", title: "Read project settings", status: "verified", detail: "Verified during the first run." },
    { id: "review", title: "Review generated notes", status: "unverified", detail: "Notes exist. No verification has been recorded." },
    { id: "handoff", title: "归档这次执行的测试记录、验证来源和下一步安排", status: "queued", detail: "Waiting for review. This long label tests narrow layouts." },
  ];
  const currentSteps = stage => [
    { ...preserved[0] },
    { id: "check", title: "Run sample checks", ...stages[stage] },
    ...preserved.slice(1).map(step => ({ ...step })),
  ];
  function transition(stage, event, id) {
    if (id !== "check") return stage;
    if (stage === 0 && event === "retry") return 1;
    if (stage === 1 && event === "result") return 2;
    if (stage === 2 && event === "verify") return 3;
    return stage;
  }
  globalThis.AriaProgressFixture = Object.freeze({ currentSteps, transition });
})();
