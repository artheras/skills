const assert = require("node:assert/strict");
const { test } = require("node:test");
require("../assets/task-progress/fixture.js");
const { currentSteps, transition } = globalThis.AriaProgressFixture;

test("only the failed step moves and verification is separate", () => {
  const before = currentSteps(0);
  for (const id of ["load", "review", "handoff", "missing"]) {
    assert.equal(transition(0, "retry", id), 0);
  }
  let stage = transition(0, "retry", "check");
  assert.equal(transition(stage, "retry", "check"), stage);
  assert.equal(transition(stage, "verify", "check"), stage);
  assert.equal(currentSteps(stage)[1].status, "running");
  stage = transition(stage, "result", "check");
  assert.equal(currentSteps(stage)[1].status, "unverified");
  stage = transition(stage, "verify", "check");
  assert.equal(currentSteps(stage)[1].status, "verified");
  assert.deepEqual(currentSteps(stage).filter(s => s.id !== "check"), before.filter(s => s.id !== "check"));
});
