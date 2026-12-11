const {test} = require("node:test");
const assert = require("node:assert/strict");
require("../assets/motion-feedback/feedback.js");
const {labelFor, mount} = AriaMotionFeedback;
test("uses explicit status wording and rejects unknown states", () => {
  assert.deepEqual(["idle","working","complete","failed"].map(labelFor),
    ["Ready to start","In progress","Complete","Needs attention"]);
  for (const state of ["passed","__proto__","constructor",null]) {
    assert.throws(() => labelFor(state), TypeError);
  }
});
test("keeps the live node stable and avoids duplicating identical announcements", () => {
  const node = () => ({
    attrs: {}, children: [], dataset: {}, mutations: 0,
    append(...children) { this.children.push(...children); },
    replaceChildren(...children) { this.children = children; },
    setAttribute(name, value) { this.attrs[name] = value; },
    set textContent(value) { this.value = value; this.mutations++; },
  });
  const host = node();
  host.ownerDocument = {createElement:node};
  const widget = mount(host);
  const [box] = host.children;
  const [decoration, copy] = box.children;
  const [label, detail] = copy.children;
  assert.equal(box.attrs.role,"status");
  assert.equal(decoration.attrs["aria-hidden"],"true");
  widget.set("working","Checking sample");
  const previous = [label.mutations, detail.mutations];
  widget.set("working","Checking sample");
  assert.deepEqual([label.mutations, detail.mutations], previous);
  assert.throws(() => widget.set("failed", {}), TypeError);
  assert.equal(box.dataset.state,"working");
  widget.set("failed","Review & retry");
  assert.equal(host.children[0],box);
  assert.equal(detail.value,"Review & retry");
  widget.set("idle");
  assert.equal(detail.value,"");
  assert.equal(detail.hidden,true);
});
