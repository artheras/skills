// SPDX-License-Identifier: Apache-2.0
"use strict";
const byId=id=>document.getElementById(id);
const variants={
 personal:{name:"Mira Chen",type:"Independent designer",eyebrow:"PORTFOLIO / SELECTED WORK",headings:{
   a:"See the work first.",b:"Design for the way people move."},
   summary:"Independent design for services people use in motion, from a field guide to a wayfinding system.",
   jump:"See selected work", evidence:"Two projects, one point of view",
   cards:[["Field Guide","An editorial map that takes a visitor from route choice to a practical kit list."],
     ["Wayfinding Studio","A visual system that helps unfamiliar visitors choose a direction."]],
   walkthrough:[["Start with a moment","A visitor needs to choose a direction with little time to stop."],
     ["Show the decision","The Field Guide gives that decision more space than background context."],
     ["Explain the test","Show how you would test the route choice; don’t invent a success metric."]]},
 company:{name:"Northline",type:"Operations software",eyebrow:"PRODUCT / SHIFT HANDOFF",headings:{
   a:"See the next shift’s blockers.",b:"Hand off work without losing the thread."},
   summary:"A work queue that helps operations teams see an open issue, who owns it, and what the next shift needs to do.",
   jump:"See the handoff example",evidence:"From open issue to clear handoff",
   cards:[["Review exceptions","Pull forward the items only a person can resolve."],["Keep the owner visible","Put the next action beside the person responsible."]],
   walkthrough:[["Spot a blocker","The delivery window needs review."],["Name the owner","Dispatch owns the decision; the next shift should not reassign it silently."],
     ["Send the right context","Keep the route note next to the decision it explains."]]},
};
const requested=new URLSearchParams(location.search).get("kind");
let kind=requested==="company"?"company":"personal";
let direction="a",evidence="a";
function paint(){
 const info=variants[kind], site=byId("concept");
 site.dataset.kind=kind;
 site.dataset.direction=direction;
 site.dataset.evidence=evidence;
 for(const id of ["personal","company"]) byId(id).setAttribute("aria-pressed",String(kind===id));
 for(const val of ["a","b"]){
  byId("direction-"+val).setAttribute("aria-pressed",String(direction===val));
  byId("evidence-"+val).setAttribute("aria-pressed",String(evidence===val));
 }
 for(const k of ["name","type","eyebrow","summary","jump"]) byId(k).textContent=info[k];
 byId("heading").textContent=info.headings[direction];
 byId("field-lines").hidden=kind!=="personal";
 byId("queue").hidden=kind!=="company";
 byId("evidence-kicker").textContent=evidence==="a"?"01 / AT A GLANCE":"01 / WALKTHROUGH";
 byId("evidence-heading").textContent=info.evidence;
 const items=evidence==="a"?info.cards:info.walkthrough;
 byId("evidence-rows").replaceChildren(...items.map(([title,text],i)=>{
   const row=document.createElement("article"), n=document.createElement("span");
   const head=document.createElement("h3"), body=document.createElement("p");
   n.textContent=String(i+1).padStart(2,"0");
   n.setAttribute("aria-hidden","true");
   head.textContent=title; body.textContent=text; row.append(n,head,body); return row;
 }));
 byId("revision").textContent="Draft "+kind+"-h"+direction+"-e"+evidence+"-r1 · Preview only, not approved.";
}
for(const id of ["personal","company"]) byId(id).addEventListener("click",()=>{
 if(id!==kind){kind=id;direction="a";evidence="a";paint();}
});
for(const val of ["a","b"]){
 byId("direction-"+val).addEventListener("click",()=>{direction=val;evidence=val;paint();});
 byId("evidence-"+val).addEventListener("click",()=>{evidence=val;paint();});
}
byId("jump").addEventListener("click",()=>byId("evidence").focus({preventScroll:true}));
paint();
