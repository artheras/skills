const assert = require("node:assert/strict");
const { test } = require("node:test");
require("../assets/change-evidence/evidence.js");
require("../assets/change-evidence/fixture.js");
const { outcome } = globalThis.AriaChangeEvidence;
const { transition, snapshot } = globalThis.AriaEvidenceFixture;

test("passed or failed requires a supplied evidence source", () => {
  assert.equal(outcome({ status: "passed", source: "  " }), "unavailable");
  assert.equal(outcome({ status: "failed", source: "" }), "unavailable");
  assert.equal(outcome({ status: "not_run" }), "not_run");
  assert.equal(outcome({ status: "passed", source: "fixture / 2" }), "passed");
  assert.equal(outcome({ status: "failed", source: "fixture / 1" }), "failed");
  assert.equal(outcome({ status: "verified-ish" }), "unavailable");
});

test("retry is scoped and recorded evidence is required before handoff", () => {
  assert.equal(transition("failed", "retry", "load"), "failed");
  assert.equal(transition("failed", "review"), "failed");
  const running = transition("failed", "retry", "check");
  assert.equal(running, "running");
  assert.equal(transition(running, "review"), "running");
  const ready = transition(running, "record");
  const first = snapshot("failed");
  const last = snapshot(transition(ready, "review"));
  assert.deepEqual(last.steps[0], first.steps[0]);
  assert.deepEqual(last.evidence.checks.map(outcome), ["passed", "not_run"]);
  assert.equal(last.stage, "handoff");
});

test("validate reports bad fields without accepting unsupported status claims", () => {
  const { validate } = globalThis.AriaChangeEvidence;
  const model = snapshot("reviewable").evidence;
  assert.deepEqual(validate(model), []);
  assert.deepEqual(validate({ state: "ready", revision: "r2", changes: [null], checks: [] }), ["changes.0.title"]);
  assert.deepEqual(validate({ ...model, checks: [{ title: "Unfounded", status: "passed" }] }), ["checks.0.source"]);
  assert.deepEqual(validate({ ...model, revision: "" }), ["revision"]);
});
