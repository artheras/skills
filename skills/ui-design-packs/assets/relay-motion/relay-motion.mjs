// SPDX-License-Identifier: Apache-2.0
// Authoring source only. The offline storyboard does not load Three.js.
import * as THREE from "three";
import {relay} from "../material-objects/relay-source.mjs";

export const duration = 3.75;
export const fps = 24;
export const fullyOpen = 1.5;
export const clipName = "Relay_Open_Hold_Close";

const phases = {
  cap: [[0,0],[.25,0],[1.08,1],[2.65,1],[3.48,0],[duration,0]],
  inner: [[0,0],[.63,0],[1.32,1],[2.25,1],[2.92,0],[duration,0]],
};

function positionAt(phase, offsets, time) {
  for (let i=1;i<phase.length;i++) {
    const [t1,v1]=phase[i];
    if(time>t1) continue;
    const [t0,v0]=phase[i-1];
    const t=Math.max(0,Math.min(1,(time-t0)/(t1-t0)));
    const eased=t*t*(3-2*t);
    return offsets.map(value=>value*(v0+(v1-v0)*eased));
  }
  return [0,0,0];
}

export function animatedRelay() {
  const mesh = relay("slate");
  const object = new THREE.Group();
  object.name = "Relay_Assembly";
  const layerNames = ["Relay_Base","Relay_Inner","Relay_Cap"];
  const layers = layerNames.map(name=>{const g=new THREE.Group();g.name=name;object.add(g);return g;});
  for (const part of [...mesh.children]) {
    const i=/^(Base slab|Brushed seam|Service notch)$/.test(part.name)?0
      : /^(Middle shelf|Dark gasket)$/.test(part.name)?1:2;
    layers[i].add(part);
  }
  const times=Array.from({length:Math.round(duration*fps)+1},(_,i)=>i/fps);
  const tracks=[
    new THREE.VectorKeyframeTrack("Relay_Cap.position",times,times.flatMap(t=>positionAt(phases.cap,[.19,.82,-.13],t))),
    new THREE.VectorKeyframeTrack("Relay_Inner.position",times,times.flatMap(t=>positionAt(phases.inner,[-.44,.26,.06],t))),
  ];
  const clip=new THREE.AnimationClip(clipName,duration,tracks);
  return {object,clip};
}
