// SPDX-License-Identifier: Apache-2.0
// Optional authoring module. The packaged gallery does not load Three.js.
import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";

export const finishes = {
  slate: {
    body: [0x142b45,.43,.32], edge: [0x637e96,.30,.62],
    top: [0x233f5d,.49,.19], inset: [0x10263b,.55,.13],
    detail: [0xb8d8eb,.32,.27],
  },
  porcelain: {
    body: [0xb5a99a,.55,.05], edge: [0x777c78,.35,.48],
    top: [0xd8c8b4,.53,.02], inset: [0x383e3c,.51,.10],
    detail: [0xe0b988,.37,.38],
  },
};

export function relay(finish) {
  if (!Object.hasOwn(finishes,finish)) throw new TypeError("Unknown finish");
  const object = new THREE.Group();
  object.name = "Relay / " + finish;
  const materials = Object.fromEntries(Object.entries(finishes[finish]).map(([name,[color,roughness,metalness]]) => [
    name, new THREE.MeshStandardMaterial({name:finish+" "+name,color,roughness,metalness}),
  ]));
  const box = (name, size, bevel, surface, position, rotation = 0) => {
    const mesh = new THREE.Mesh(new RoundedBoxGeometry(...size,2,bevel), materials[surface]);
    mesh.name = name;
    mesh.position.set(...position);
    mesh.rotation.y = rotation;
    mesh.castShadow = mesh.receiveShadow = true;
    object.add(mesh);
    return mesh;
  };
  box("Base slab",[2.20,.30,1.64],.105,"body",[0,.16,0],-.09);
  box("Brushed seam",[2.13,.075,1.58],.032,"edge",[0,.319,0],-.09);
  box("Middle shelf",[2.01,.24,1.49],.082,"body",[-.04,.47,-.025],.14);
  box("Dark gasket",[1.86,.085,1.35],.038,"inset",[-.075,.60,-.057],.14);
  const angle = -.12;
  box("Top ceramic deck",[1.89,.23,1.43],.088,"top",[.12,.747,.01],angle);
  const deckItem = (name,size,bevel,surface,x,y,z) => box(name,size,bevel,surface,[
    .12+x*Math.cos(angle)+z*Math.sin(angle),y,.01-x*Math.sin(angle)+z*Math.cos(angle),
  ],angle);
  deckItem("Recessed reader",[.83,.029,.77],.014,"inset",-.33,.859,-.035);
  deckItem("Reader rim",[.67,.062,.61],.027,"edge",-.33,.888,-.035);
  deckItem("Reader center",[.54,.030,.48],.014,"inset",-.33,.922,-.035);
  for (let i=0;i<3;i++) deckItem("Inlaid status slot "+(i+1),[.32,.016,.056],.007,i===0?"detail":"edge",.43,.862,i*.13-.13);
  box("Service notch",[.46,.07,.026],.012,"inset",[.39,.155,.795],-.09);
  return object;
}
