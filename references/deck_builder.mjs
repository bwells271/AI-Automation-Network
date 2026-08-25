// Reusable layout toolkit for building a frameless Excalidraw teaching deck.
// A deck script imports these helpers, defines one function per slide (in local
// 1920x1080 coords), then calls writeDeck(). This is the exact toolkit used to
// build every deck, so the process stays identical each time.
//
// Usage (author a deck like this):
//
//   import { C, slide, head, text, ctext, rect, ellipse, label, line, arrow, dot, writeDeck }
//     from '<skill>/references/deck_builder.mjs';
//
//   slide(() => { head('01 · TOPIC', 'Slide title', 'one-line subtitle'); ...diagram... });
//   slide(() => { ... });
//   writeDeck('data/assets/output/excalidraw-decks/<slug>');
//
// Then render per-slide PNGs with references/render_excalidraw.py, view, fix, repeat.

import fs from 'node:fs';

export const SLIDE_W = 1920, SLIDE_H = 1080, GAP = 240;

// Brand palette — mirrors references/color-palette.md. Edit that file for brand
// changes and keep this in sync (it is the machine-readable copy).
export const C = {
  canvas:'#0b0018', panel:'#1A0E26', panelStroke:'#4A2E63',
  white:'#FFFFFF', accent:'#DD72E2', body:'#B8A0C4', pink:'#FF2FB3',
  primaryF:'#FF2FB3', primaryS:'#FF8AD4', secondaryF:'#B010B8', secondaryS:'#DD72E2',
  neutralF:'#3A2154', neutralS:'#8B6BA8', startF:'#6D28D9', startS:'#B79CF0',
  endF:'#0E7C6B', endS:'#4FD1B5', aiF:'#7C2FB0', aiS:'#DD72E2',
  codeBase:'#E6D8F0', codeStr:'#4FD1B5', line:'#8B6BA8', lineEm:'#DD72E2',
};

const CW = 0.6; // monospace char-width factor for width/centering estimates
let S = 1000; const seed = () => ++S;
let cur = [];               // elements of the slide currently being built
const SLIDES = [];          // all slides, each an element array (local coords)

function push(o){ cur.push(o); return o; }
function baseEl(type,x,y,w,h,o={}){ return { id:o.id||('e'+seed()), type, x,y,width:w,height:h,angle:0,
  strokeColor:'#fff', backgroundColor:'transparent', fillStyle:'solid', strokeWidth:2, strokeStyle:'solid',
  roughness:0, opacity:100, groupIds:[], frameId:null, roundness:null, seed:seed(), version:1,
  versionNonce:seed(), isDeleted:false, boundElements:null, link:null, locked:false, ...o }; }

export function text(x,y,str,{size=16,color=C.white,align='left',lh=1.25,w}={}){
  const lines=String(str).split('\n');
  const width=w||Math.max(...lines.map(l=>l.length))*size*CW;
  return push(baseEl('text',x,y,width,lines.length*size*lh,{ strokeColor:color, text:str, originalText:str,
    fontSize:size, fontFamily:3, textAlign:align, verticalAlign:'top', containerId:null, lineHeight:lh })); }

export function ctext(cx,y,str,o={}){ const size=o.size||16;
  const w=String(str).split('\n').reduce((m,l)=>Math.max(m,l.length),0)*size*CW;
  return text(cx-w/2, y, str, {...o, align:'center'}); }

export function rect(x,y,w,h,{fill=C.neutralF,stroke=C.neutralS,round=true,sw=2,dashed=false}={}){
  return push(baseEl('rectangle',x,y,w,h,{ backgroundColor:fill, strokeColor:stroke, strokeWidth:sw,
    strokeStyle:dashed?'dashed':'solid', roundness:round?{type:3}:null })); }

export function ellipse(x,y,w,h,{fill=C.neutralF,stroke=C.neutralS,sw=2}={}){
  return push(baseEl('ellipse',x,y,w,h,{ backgroundColor:fill, strokeColor:stroke, strokeWidth:sw })); }

export function diamond(x,y,w,h,{fill=C.neutralF,stroke=C.neutralS,sw=2}={}){
  return push(baseEl('diamond',x,y,w,h,{ backgroundColor:fill, strokeColor:stroke, strokeWidth:sw })); }

// centered bound label inside a container shape (auto text-centering by excalidraw)
export function label(container,str,{size=16,color=C.white}={}){
  const w=String(str).length*size*CW, h=size*1.25;
  const cx=container.x+container.width/2, cy=container.y+container.height/2;
  const t=push(baseEl('text',cx-w/2,cy-h/2,w,h,{ strokeColor:color, text:str, originalText:str, fontSize:size,
    fontFamily:3, textAlign:'center', verticalAlign:'middle', containerId:container.id, lineHeight:1.25 }));
  container.boundElements=(container.boundElements||[]).concat([{id:t.id,type:'text'}]); return t; }

export function line(x,y,pts,{color=C.line,sw=2,dashed=false}={}){
  const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
  return push(baseEl('line',x,y,Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys),
    { strokeColor:color, strokeWidth:sw, strokeStyle:dashed?'dashed':'solid', points:pts })); }

// arrow with optional binding to a start/end shape (bound arrows stay attached)
export function arrow(x,y,pts,{color=C.accent,sw=2,startEl,endEl,head='arrow'}={}){
  const xs=pts.map(p=>p[0]),ys=pts.map(p=>p[1]);
  const a=push(baseEl('arrow',x,y,Math.max(...xs)-Math.min(...xs),Math.max(...ys)-Math.min(...ys),
    { strokeColor:color, strokeWidth:sw, points:pts, startArrowhead:null, endArrowhead:head,
      startBinding:startEl?{elementId:startEl.id,focus:0,gap:4}:null,
      endBinding:endEl?{elementId:endEl.id,focus:0,gap:4}:null }));
  if(startEl) startEl.boundElements=(startEl.boundElements||[]).concat([{id:a.id,type:'arrow'}]);
  if(endEl) endEl.boundElements=(endEl.boundElements||[]).concat([{id:a.id,type:'arrow'}]);
  return a; }

export function dot(cx,cy,r,{fill=C.pink}={}){
  return push(baseEl('ellipse',cx-r,cy-r,r*2,r*2,{ backgroundColor:fill, strokeColor:fill, strokeWidth:1 })); }

// Standard slide header: kicker + title (+ optional second title line) + subtitle.
export function head(kick,title,sub,{title2}={}){
  text(100,60,kick,{size:22,color:C.accent});
  text(100,95,title,{size:58,color:C.white});
  let y=175;
  if(title2){ text(100,168,title2,{size:58,color:C.accent}); y=250; }
  if(sub) text(100,y,sub,{size:26,color:C.body,lh:1.35});
}

// Begin a new slide. `fn` draws into the shared `cur` array in LOCAL 0-based coords.
export function slide(fn){ cur=[]; fn(); SLIDES.push(cur); return SLIDES.length; }

const wrap = (elements) => ({ type:'excalidraw', version:2, source:'https://excalidraw.com',
  elements, appState:{ viewBackgroundColor:C.canvas, gridSize:null }, files:{} });

// Write per-slide files (local coords, for review) + a combined pannable deck
// (each slide x-shifted by i*(SLIDE_W+GAP)). Returns the list of paths written.
export function writeDeck(outDir){
  fs.mkdirSync(outDir, { recursive:true });
  const paths = [];
  SLIDES.forEach((sl,i)=>{ const n=String(i+1).padStart(2,'0');
    const p=`${outDir}/slide-${n}.excalidraw`;
    fs.writeFileSync(p, JSON.stringify(wrap(sl),null,2)); paths.push(p); });
  const combined=[];
  SLIDES.forEach((sl,i)=>{ const ox=i*(SLIDE_W+GAP);
    sl.forEach(el=>{ const c=JSON.parse(JSON.stringify(el)); c.x+=ox; combined.push(c); }); });
  const cp=`${outDir}/deck-combined.excalidraw`;
  fs.writeFileSync(cp, JSON.stringify(wrap(combined),null,2)); paths.push(cp);
  console.log(`wrote ${SLIDES.length} slides + combined (${combined.length} els) to ${outDir}`);
  return paths;
}
