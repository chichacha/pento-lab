// Top-down plans of a PentoStack, sliced at each integer cell height.
// A diagram is derived from the saved cell coordinates, never from a projection
// of the 3D camera, so hidden pieces on lower floors remain visible.
import {framingSettings,rasterDimensions,previewDimensions} from './pento-framing.js';

export function stackHeight(fig) {
  let height=0;
  for (const p of fig.pieces) for (const c of p.cells) height=Math.max(height,c[1]+1);
  return height;
}
// Manual column counts are portable presentation settings, not puzzle geometry.
export function layerColumns(value) {
  const count=Number(value);
  return Number.isInteger(count)&&count>=1&&count<=6?String(count):'auto';
}
export function layerPlan(fig, selection='all', framing={}, options={}) {
  const {shape,edge,margin}=framingSettings(framing), height=stackHeight(fig);
  const n=Math.max(1,height), chosen=Number(selection);
  const all=selection==='all'||!Number.isInteger(chosen)||chosen<1||chosen>n;
  const floors=all ? Array.from({length:n},(_,i)=>i+1) : [chosen];
  const layers=new Map(floors.map(number=>[number,{number,cells:[]}]));
  for(const [index,p] of fig.pieces.entries()) for(const [x,y,z] of p.cells) {
    layers.get(y+1)?.cells.push({x,z,k:p.k,index});
  }
  // When the floor is hidden, crop all diagrams to the SAME footprint.
  // Using the whole sculpture (rather than the individual floor) preserves
  // horizontal alignment and scale, including when exporting just one floor.
  let minX=0,minZ=0,boardWidth=fig.width,boardDepth=fig.depth;
  const cells=fig.pieces.flatMap(p=>p.cells);
  if(options.floor===false&&cells.length){
    minX=Math.min(...cells.map(c=>c[0]));minZ=Math.min(...cells.map(c=>c[2]));
    boardWidth=Math.max(...cells.map(c=>c[0]))-minX+1;
    boardDepth=Math.max(...cells.map(c=>c[2]))-minZ+1;
  }
  const labelHeight=.9,gap=.8,panelW=boardWidth,panelH=boardDepth+labelHeight;
  const explicit=layerColumns(options.columns);
  let columns=1;
  if(explicit!=='auto')columns=Math.min(floors.length,Number(explicit));
  else if(shape==='fit'&&floors.length<=4)columns=floors.length;
  else {
    // Auto Fit starts with a compact landscape sheet; explicit image
    // shapes instead favor arrangements that fill that shape efficiently.
    const preferred=shape==='fit'?1.5:Number(shape);
    let best=Infinity;
    for(let cols=1;cols<=floors.length;cols++){
      const r=Math.ceil(floors.length/cols);
      const w=cols*panelW+(cols-1)*gap,h=r*panelH+(r-1)*gap;
      const score=Math.abs(Math.log((w/h)/preferred)) + .5*(cols*r-floors.length)/floors.length;
      if(score<best){best=score;columns=cols;}
    }
  }
  const rows=Math.ceil(floors.length/columns);
  const contentW=columns*panelW+(columns-1)*gap,contentH=rows*panelH+(rows-1)*gap;
  const pad=1+2*Math.max(.005,margin/100);
  const ratio=shape==='fit'?contentW/contentH:Number(shape);
  const {width,height:pixelHeight}=rasterDimensions(ratio,edge);
  return {width,height:pixelHeight,stackHeight:height,boardWidth,boardDepth,minX,minZ,
    columns,rows,contentW,contentH,pad,labelHeight,gap,layers:[...layers.values()]};
}
function contrast(hex) {
  const h=String(hex).replace('#','');
  if(!/^[0-9a-f]{6}$/i.test(h))return '#272334';
  const [r,g,b]=[0,2,4].map(i=>parseInt(h.slice(i,i+2),16)/255);
  return .2126*r+.7152*g+.0722*b<.54?'#fff':'#29243b';
}
export function paintLayerSheet(canvas,plan,style,maxEdge) {
  const {width,height}=previewDimensions(plan.width,plan.height,maxEdge);
  canvas.width=width;canvas.height=height;
  const ctx=canvas.getContext('2d');
  if(!ctx)throw new Error('Could not render layer diagrams');
  ctx.clearRect(0,0,width,height);
  if(style.background){ctx.fillStyle=style.background;ctx.fillRect(0,0,width,height);}
  const scale=Math.min(width/(plan.contentW*plan.pad),height/(plan.contentH*plan.pad));
  ctx.setTransform(scale,0,0,scale,(width-plan.contentW*scale)/2,(height-plan.contentH*scale)/2);
  const labelColor=style.background?contrast(style.background):'#29243b';
  for(const [i,layer] of plan.layers.entries()){
    const x0=(i%plan.columns)*(plan.boardWidth+plan.gap);
    const y0=Math.floor(i/plan.columns)*(plan.boardDepth+plan.labelHeight+plan.gap);
    ctx.fillStyle=labelColor;ctx.font='700 .66px "Atkinson Hyperlegible", system-ui, sans-serif';
    ctx.textAlign='left';ctx.textBaseline='middle';
    ctx.fillText(layer.number+'F',x0+.04,y0+plan.labelHeight*.46);
    const yGrid=y0+plan.labelHeight;
    if(style.floor){
      ctx.fillStyle='#d9d6e0';
      for(let x=0;x<plan.boardWidth;x++)for(let z=0;z<plan.boardDepth;z++)ctx.fillRect(x0+x+.035,yGrid+z+.035,.93,.93);
    }
    const occupied=new Map(layer.cells.map(c=>[c.x+','+c.z,c]));
    for(const cell of layer.cells){
      const x=x0+cell.x-plan.minX,z=yGrid+cell.z-plan.minZ,fill=style.colors[cell.k]||'#b8b3c5';
      ctx.fillStyle=fill;
      ctx.fillRect(x+.035,z+.035,.93,.93);
      // Outline piece boundaries, including between duplicate colours.
      ctx.beginPath();ctx.strokeStyle='rgba(34,53,111,.45)';ctx.lineWidth=.035;
      if(occupied.get((cell.x-1)+','+cell.z)?.index!==cell.index){ctx.moveTo(x+.035,z+.035);ctx.lineTo(x+.035,z+.965);}
      if(occupied.get((cell.x+1)+','+cell.z)?.index!==cell.index){ctx.moveTo(x+.965,z+.035);ctx.lineTo(x+.965,z+.965);}
      if(occupied.get(cell.x+','+(cell.z-1))?.index!==cell.index){ctx.moveTo(x+.035,z+.035);ctx.lineTo(x+.965,z+.035);}
      if(occupied.get(cell.x+','+(cell.z+1))?.index!==cell.index){ctx.moveTo(x+.035,z+.965);ctx.lineTo(x+.965,z+.965);}
      ctx.stroke();
      if(style.letters){
        ctx.fillStyle=contrast(fill);ctx.font='700 .47px "Atkinson Hyperlegible", system-ui, sans-serif';
        ctx.textAlign='center';ctx.textBaseline='middle';ctx.fillText(cell.k,x+.5,z+.53);
      }
    }
  }
  ctx.setTransform(1,0,0,1,0,0);
  return {width,height};
}
