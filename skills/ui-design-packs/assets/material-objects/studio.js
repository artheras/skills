// SPDX-License-Identifier: Apache-2.0
"use strict";
const get = id => document.getElementById(id);
const images = {
  slate: {name:"Slate",description:"Slate / satin body and a brushed seam.", color:"Slate blue"},
  porcelain: {name:"Porcelain",description:"Porcelain / warm ceramic with graphite trim.", color:"Warm ivory"},
};
const angleNames = {studio:"Studio",profile:"Low angle"};
let finish = "slate", angle = "studio";
function refresh() {
  const f = images[finish];
  const stem = finish+"-"+angle+".png";
  get("poster").src = stem;
  get("poster").alt = f.color+" layered Relay model, "+angleNames[angle].toLowerCase()+" view.";
  get("poster").closest("figure").dataset.finish = finish;
  get("caption").textContent = f.name+" · "+angleNames[angle]+" view";
  get("spec").textContent = f.description;
  get("model").href = finish+".glb";
  get("raster").href = stem;
  for(const b of document.querySelectorAll("[data-finish], [data-angle]")) {
    if(b.tagName!=="BUTTON") continue;
    b.setAttribute("aria-pressed",String(b.dataset.finish===finish||b.dataset.angle===angle));
  }
}
for(const b of document.querySelectorAll("button[data-finish],button[data-angle]")) b.addEventListener("click",()=>{
  if(b.dataset.finish) finish=b.dataset.finish;
  if(b.dataset.angle) angle=b.dataset.angle;
  refresh();
});
get("controls").hidden=false;
