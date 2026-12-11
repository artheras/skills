// SPDX-License-Identifier: Apache-2.0
"use strict";
const notes={
 label:{step:"01 / SKETCH",title:"The first draft names a place.",copy:"The original intake label says where to put a return, but not what happens next.",artifact:"Sketch label: “Return shelf”"},
 test:{step:"02 / CHECK",title:"The second shift needs an action.",copy:"In this fictional walkthrough, the person on the next shift can find the returned box but cannot tell whether it is ready to restock.",artifact:"Walkthrough note: “Who checks it?” remains unanswered."},
 decision:{step:"03 / DECISION",title:"Name the next action.",copy:"Replace the location-only label with the actual next step. Keep unchecked returns separate from items ready to go back.",artifact:"Revised label: “Needs inspection”"},
};
const $=id=>document.getElementById(id);
let current="label", mode="discovery", light=1;
function select(key, announce=true) {
 current=key;
 const record=notes[key];
 for(const [id,value] of [["record-step",record.step],["record-title",record.title],["record-copy",record.copy],["record-artifact",record.artifact]]) $(id).textContent=value;
 for(const b of document.querySelectorAll("[data-record]")) b.setAttribute("aria-pressed",String(b.dataset.record===key));
 if(announce) $("status").textContent="Showing "+record.step.toLowerCase().split("/ ")[1]+" note.";
}
function setMode(next){
 mode=next;
 $("shelf").dataset.light="1";
 light=1;
 $("points").hidden=mode==="decoration";
 $("move").hidden=mode==="discovery";
 $("decoration").setAttribute("aria-pressed",String(mode==="decoration"));
 $("discovery").setAttribute("aria-pressed",String(mode==="discovery"));
 $("hint").textContent=mode==="decoration"?"Try moving the light. Compare what happens to the note.":"Choose a point to reveal the note for that step.";
 $("status").textContent="";
}
for(const key of ["decoration","discovery"])$(key).addEventListener("click",()=>setMode(key));
for(const b of document.querySelectorAll("[data-record]")) b.addEventListener("click",()=>select(b.dataset.record));
$("move").addEventListener("click",()=>{
 light=light%3+1;
 $("shelf").dataset.light=String(light);
 $("status").textContent="Light moved. The "+notes[current].step.toLowerCase().split("/ ")[1]+" note did not change.";
});
select("label",false);
