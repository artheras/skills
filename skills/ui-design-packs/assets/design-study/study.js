// SPDX-License-Identifier: Apache-2.0
"use strict";
const $=id=>document.getElementById(id);
const data=AriaStudyFixture;
const variants={
  workbench:["RESEARCH OPERATIONS / "+data.period,"Find the claim that needs review.","Compare draft numbers against the supplied source. Review exceptions before handing off the memo."],
  briefing:["REVIEW BRIEF / "+data.period,"The draft overstates gross margin.","Review the main finding first, then check the claim register if you need the underlying evidence."],
  mixed:["RESEARCH OPERATIONS / "+data.period,"Find the claim that needs review.","The workbench introduction stays; the briefing’s key finding moves ahead of the full claims register."],
};
function setDirection(id){
  $("main").dataset.direction=id;
  for(const key of Object.keys(variants)) $(key).setAttribute("aria-pressed",String(key===id));
  const [eyebrow,title,description]=variants[id];
  $("eyebrow").textContent=eyebrow;
  $("heading").textContent=title;
  $("description").textContent=description;
  const main=$("main");
  if(id==="workbench") main.insertBefore(main.querySelector(".register"),main.querySelector(".proof"));
  else main.insertBefore(main.querySelector(".proof"),main.querySelector(".register"));
}
const model={
  noun:"claims",placeholder:"Try “margin” or “revenue”",filters:["Difference","Matched","Needs evidence"],
  firstTitle:"No claims yet",firstHelp:"The register fills when there are results to review.",
  rows:data.rows,
};
AriaBrowseDetail.mount($("browse"),model,{
  firstUse:"../browse-detail/first-use.svg",noMatch:"../browse-detail/no-match.svg",
});
for(const [label,value] of [["Draft",data.claim],["Source",data.source],["Difference",data.delta]]){
  const item=document.createElement("div"), number=document.createElement("strong"), key=document.createElement("span");
  number.textContent=value;
  key.textContent=label;
  item.append(number,key);
  $("metrics").append(item);
}
$("proof-note").textContent=data.sourceLabel+" · "+data.location+" · Snapshot as of "+data.cutoff;
$("excerpt-caption").textContent=data.location;
$("excerpt-note").textContent=data.sourceLabel+" · As of "+data.cutoff;
$("excerpt-value").textContent=data.source;
for(const b of document.querySelectorAll(".source-jump")) b.addEventListener("click",()=>{
  const details=$("source-excerpt");
  details.open=true;
  const summary=details.querySelector("summary");
  summary.focus({preventScroll:true});
  summary.scrollIntoView({block:"nearest"});
});
$("open").addEventListener("click",()=>{
  // The main action intentionally resets search to bring the flagged claim into view.
  const input=$("browse").querySelector("input");
  input.value="";
  input.dispatchEvent(new Event("input",{bubbles:true}));
  $("browse").querySelector(".abd-chip").click();
  const first=$("browse").querySelector(".abd-row");
  first.click();
  $("browse").querySelector(".abd-detail h2")?.scrollIntoView({block:"nearest"});
});
for(const key of Object.keys(variants)) $(key).addEventListener("click",()=>setDirection(key));
setDirection("workbench");
