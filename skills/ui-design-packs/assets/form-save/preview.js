// SPDX-License-Identifier: Apache-2.0
"use strict";
const $ = id => document.getElementById(id);
const profile = {title:"Workspace profile", fields:[
  {id:"workspace",kind:"text",label:"Workspace name",required:true,value:"Northstar Research"},
  {id:"contact",kind:"email",label:"Contact email",required:true,value:"research@example.com"},
  {id:"handoff",kind:"textarea",label:"Handoff note",hint:"Give the next reviewer one concrete next step.",value:"Confirm the figures against the source table before sharing the draft."},
]};
const controller = AriaFormSave.mount($("form"), profile, {
  onDirtyChange(dirty) { $("invalid").setAttribute("aria-disabled",String(dirty)); },
  async onSave() {
    const fails = $("fail").checked;
    await new Promise(resolve => setTimeout(resolve,950));
    return {status:fails ? "failed" : "saved"};
  },
});
$("invalid").addEventListener("click", () => {
  if (controller.isDirty()) return;
  const workspace = $("form").querySelector("[name=workspace]");
  const contact = $("form").querySelector("[name=contact]");
  workspace.value = "";
  contact.value = "not-an-email";
  contact.dispatchEvent(new Event("input",{bubbles:true}));
  $("form").querySelector("form").requestSubmit();
});
