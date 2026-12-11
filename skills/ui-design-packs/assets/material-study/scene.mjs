// Original fictional cabinet. No source images or third-party model assets.
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';

const W=960,H=680;
const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
renderer.setSize(W,H,false);
renderer.setPixelRatio(1);
renderer.setClearColor(0xf7f5ef,1);
renderer.toneMapping=THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure=1.06;
renderer.outputColorSpace=THREE.SRGBColorSpace;
document.body.append(renderer.domElement);

const scene=new THREE.Scene();
scene.background=new THREE.Color(0xf7f5ef);
const camera=new THREE.PerspectiveCamera(30,W/H,.06,100);
const root=new THREE.Group();
scene.add(root);
scene.add(new THREE.HemisphereLight(0xfffdf7,0xaca096,2.20));
const key=new THREE.DirectionalLight(0xfff5e8,2.45);
key.position.set(-3,5.2,3.4);scene.add(key);
const fill=new THREE.DirectionalLight(0xeaf1fa,.83);
fill.position.set(3.7,2,-3.1);scene.add(fill);
const floor=new THREE.Mesh(new THREE.PlaneGeometry(200,200),new THREE.MeshBasicMaterial({color:0xf7f5ef,toneMapped:false}));
floor.rotation.x=-Math.PI/2;floor.position.y=-.002;floor.name='Studio floor (not exported)';scene.add(floor);

function seeded(seed){
 return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
}
function grain(seed,vertical){
 const c=document.createElement('canvas');c.width=512;c.height=256;
 const x=c.getContext('2d'),image=x.createImageData(c.width,c.height),rand=seeded(seed);
 const phases=Array.from({length:4},()=>rand()*Math.PI*2);
 for(let j=0;j<c.height;j++)for(let i=0;i<c.width;i++){
   const u=vertical?j/c.height:i/c.width,v=vertical?i/c.width:j/c.height;
   const knot=Math.exp(-((u-.60)**2*37+(v-.44)**2*59));
   const w=v+.014*Math.sin(7*u+phases[0]+v*3)+.005*Math.sin(24*u+phases[1])+.027*knot*Math.sin(14*u+phases[2]);
   const calc=4.8*Math.sin(35*w+phases[0])+3.5*Math.sin(105*w+phases[1]+.8*Math.sin(u*7))+2.1*Math.sin(309*w+phases[2]);
   const pore=(Math.sin(540*w+phases[3]+3*Math.sin(50*u))>.85?-5:0);
   const n=calc+pore+3*(rand()-.5);
   const k=(j*c.width+i)*4;
   image.data.set([118+n,81+n*.75,57+n*.65,255],k);
 }
 x.putImageData(image,0,0);
 const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;
 return t;
}
const wood=[
 new THREE.MeshStandardMaterial({map:grain(8,false),color:0xffffff,roughness:.47}),
 new THREE.MeshStandardMaterial({map:grain(38,false),color:0xffffff,roughness:.53}),
 new THREE.MeshStandardMaterial({map:grain(83,true),color:0xeddfd0,roughness:.51})
];
const clay=new THREE.MeshStandardMaterial({color:0xb9b2a8,roughness:.74});
const inner=new THREE.MeshStandardMaterial({color:0x49372a,roughness:.86,side:THREE.DoubleSide});
const lip=new THREE.MeshStandardMaterial({color:0x5c4332,roughness:.62});
const handle=new THREE.MeshStandardMaterial({color:0x3b3025,roughness:.57,metalness:.38});
const white=new THREE.MeshStandardMaterial({color:0xc7c2b9,roughness:.84});
const groundGroup=new THREE.Group();scene.add(groundGroup);

function shadowMap(){
 const c=document.createElement('canvas');c.width=128;c.height=128;
 const x=c.getContext('2d'),g=x.createRadialGradient(64,64,0,64,64,63);
 for(const [t,a] of [[0,.80],[.23,.55],[.52,.24],[.77,.067],[1,0]])g.addColorStop(t,`rgba(50,36,26,${a})`);
 x.fillStyle=g;x.fillRect(0,0,128,128);
 return new THREE.CanvasTexture(c);
}
const shade=shadowMap();
function softShadow(x,z,w,d,alpha){
 const o=new THREE.Mesh(new THREE.PlaneGeometry(w,d),new THREE.MeshBasicMaterial({map:shade,transparent:true,opacity:alpha,depthWrite:false,toneMapped:false}));
 o.rotation.x=-Math.PI/2;o.position.set(x,groundGroup.children.length*.00006,z);
 groundGroup.add(o);
}
softShadow(.23,-.07,2.28,1.30,.28);
softShadow(.05,.015,1.80,.68,.25);
for(const x of [-.65,.65])for(const z of [-.16,.16]){
 softShadow(x,z,.24,.20,.51);softShadow(x,z,.12,.11,.65);
}
function mesh(o,mat,x,y,z,name){
 const m=new THREE.Mesh(o,mat);
 m.position.set(x,y,z);m.name=name;root.add(m);return m;
}
function box(w,h,d,x,y,z,material,name,bevel=.009){
 const o=bevel?new RoundedBoxGeometry(w,h,d,2,bevel):new THREE.BoxGeometry(w,h,d);
 return mesh(o,material,x,y,z,name);
}
function panelWithOpening(material){
 const x0=-.716,x1=.716,y0=.204,y1=.719;
 const s=new THREE.Shape();
 s.moveTo(x0,y0);s.lineTo(x1,y0);s.lineTo(x1,y1);s.lineTo(x0,y1);s.closePath();
 const cx=.399,cy=.348,w=.217,h=.108,r=.018;
 const hole=new THREE.Path();
 const a=cx-w/2,b=cx+w/2,c=cy-h/2,d=cy+h/2;
 hole.moveTo(a+r,c);hole.quadraticCurveTo(a,c,a,c+r);hole.lineTo(a,d-r);
 hole.quadraticCurveTo(a,d,a+r,d);hole.lineTo(b-r,d);hole.quadraticCurveTo(b,d,b,d-r);
 hole.lineTo(b,c+r);hole.quadraticCurveTo(b,c,b-r,c);hole.closePath();
 s.holes.push(hole);
 return mesh(new THREE.ExtrudeGeometry(s,{depth:.027,bevelEnabled:true,bevelSize:.003,bevelThickness:.003,bevelSegments:2,curveSegments:6}),[material,lip],0,0,-.24,'Rear panel with recessed cable opening');
}
function cabinet(stage){
 root.clear();groundGroup.visible=stage!==0;
 if(stage===0){
   box(1.50,.57,.49,0,.449,0,white,'Unfinished blockout',0);
   for(const x of [-.65,.65])for(const z of [-.16,.16])
     box(.065,.167,.065,x,.0835,z,white,'Blockout leg',0);
   return;
 }
 const m=stage===2?wood:[clay,clay,clay];
 box(1.52,.035,.506,0,.737,0,m[0],'Top board',.008);
 box(1.49,.031,.485,0,.185,0,m[0],'Bottom board',.007);
 for(const x of [-.729,.729])box(.041,.532,.478,x,.459,0,m[2],'Side panel',.010);
 box(.022,.506,.401,0,.455,-.017,m[2],'Interior partition',.004);
 panelWithOpening(m[1]);
 for(const x of [-.364,.364]){
   box(.711,.507,.033,x,.462,.237,m[x<0?0:1],x<0?'Left door':'Right door',.009);
   const h=x<0?x+.228:x-.228;
   box(.108,.013,.018,h,.520,.258,handle,'Pull stem',.005);
   for(const d of [-.038,.038])box(.013,.013,.017,h+d,.520,.247,handle,'Pull mounting post',.003);
 }
 for(const x of [-.65,.65])for(const z of [-.16,.16]){
   const leg=mesh(new THREE.CylinderGeometry(.035,.025,.170,16),m[2],x,.085,z,'Tapered leg');
   leg.rotation.z=x<0?-.045:.045;
 }
 box(.22,.12,.022,.399,.348,-.164,inner,'Recess interior, behind the rear opening',.003);
}
function pose(view){
 if(view==='rear'){
   camera.position.set(-.88,1.25,-2.86);camera.lookAt(.06,.385,0);
 }else{
   camera.position.set(2.02,1.71,3.05);camera.lookAt(0,.365,0);
 }
}
window.study={
 render(stage,view='front'){cabinet(stage);pose(view);renderer.render(scene,camera);},
 async glb(){
   cabinet(2);
   const result=await new GLTFExporter().parseAsync(root,{binary:true,maxTextureSize:512});
   return Array.from(new Uint8Array(result));
 }
};
window.study.render(2);
