// SPDX-License-Identifier: Apache-2.0
"use strict";
const $=id=>document.getElementById(id);
const film=$("film"), poster=$("poster"), status=$("status");
const preference=matchMedia("(prefers-reduced-motion: reduce)");
const states={
  assembled:{alt:"Relay’s top, middle, and base aligned in their assembled position.",label:"01 / Assembled"},
  expanded:{alt:"Relay’s cap raised, middle layer offset left, and base fixed beneath both.",label:"02 / Expanded"},
  play:{label:"03 / Motion preview"},
};
let active="assembled";
let version=0;
function show(name){
  active=name;
  version++;
  poster.hidden=name==="play";
  film.hidden=name!=="play";
  if(name!=="play"){
    film.pause();
    poster.src=name+".png";
    poster.alt=states[name].alt;
  }
  for(const key of Object.keys(states)) $(key).setAttribute("aria-pressed",String(name===key));
  status.textContent=states[name].label;
}
function hint(){
  $("preference").textContent=preference.matches
    ?"Reduced motion is on. Use the two stills, or explicitly play the short clip."
    :"A still frame by default. Nothing autoplays.";
}
for(const name of ["assembled","expanded"]) $(name).addEventListener("click",()=>show(name));
$("play").addEventListener("click",async()=>{
  show("play");
  const clicked=version;
  film.currentTime=0;
  try { await film.play(); }
  catch {
    if(clicked!==version) return;
    show("assembled");
    status.textContent="Playback unavailable. Use a still or download the MP4.";
  }
});
film.addEventListener("ended",()=>{
  if(active==="play"){
    const inside=film.contains(document.activeElement);
    show("assembled");
    if(inside) $("play").focus();
    status.textContent="Assembled again. Replay whenever you’re ready.";
  }
});
preference.addEventListener("change",()=>{
  hint();
  if(preference.matches&&active==="play"){
    const inside=film.contains(document.activeElement);
    show("assembled");
    if(inside) $("play").focus();
  }
});
hint();
$("preview-actions").hidden=false;
