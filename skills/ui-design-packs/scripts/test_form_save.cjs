const assert = require("node:assert/strict");
const {test} = require("node:test");
require("../assets/form-save/form.js");
test("form schema prevents duplicate IDs and unsupported kinds", () => {
  const field = {id:"contact-email",kind:"email",label:"Contact email"};
  assert.doesNotThrow(() => AriaFormSave.inspectFields([field]));
  assert.throws(() => AriaFormSave.inspectFields([field,field]), TypeError);
  assert.throws(() => AriaFormSave.inspectFields([{...field,id:"bad id"}]), TypeError);
  assert.throws(() => AriaFormSave.inspectFields([{...field,kind:"file"}]), TypeError);
});
test("dirty checking distinguishes pending edits from the submitted snapshot", () => {
  const submitted = Object.freeze({name:"Aria",handoff:"Review period"});
  assert.equal(AriaFormSave.difference({...submitted},submitted),false);
  assert.equal(AriaFormSave.difference({...submitted,handoff:"Review period and units"},submitted),true);
});
