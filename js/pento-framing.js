// PentoStack artwork camera: fit visible geometry in an orthographic view.
// Independent of the editable placement floor and the editor's zoom.
export const FRAME_DEFAULTS = Object.freeze({shape:'fit', edge:2000, margin:6});
const SHAPES = new Set(['fit','1','0.75','1.3333','0.5625','1.7778']);
const bounded = (value,min,max,fallback) => {
  if (value == null || value === '' || !Number.isFinite(Number(value))) return fallback;
  return Math.max(min,Math.min(max,Math.round(Number(value))));
};
export function framingSettings(input = {}) {
  input = input || {};
  return {
    shape:SHAPES.has(input.shape) ? input.shape : FRAME_DEFAULTS.shape,
    edge:bounded(input.edge,256,4096,FRAME_DEFAULTS.edge),
    margin:bounded(input.margin,0,30,FRAME_DEFAULTS.margin)
  };
}
const dot = (a,b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
export function cameraBasis(yaw, pitch) {
  const cy=Math.cos(yaw), sy=Math.sin(yaw), cp=Math.cos(pitch), sp=Math.sin(pitch);
  return {right:[cy,0,-sy],up:[-sy*sp,cp,-cy*sp],back:[sy*cp,sp,cy*cp]};
}
export function rasterDimensions(ratio, edge) {
  const width = ratio >= 1 ? edge : Math.max(1,Math.round(edge*ratio));
  const height = ratio >= 1 ? Math.max(1,Math.round(edge/ratio)) : edge;
  return {width,height};
}
export function previewDimensions(width,height,cap) {
  if (!Number.isFinite(cap) || Math.max(width,height) <= cap) return {width,height};
  const scale=cap/Math.max(width,height);
  return {width:Math.max(1,Math.round(width*scale)),height:Math.max(1,Math.round(height*scale))};
}
// points: world-space corners of the visible mesh bounds (or the empty board).
// Framing in camera space avoids excess room from an off-centre sculpture or
// a large floor which is not part of the exported image.
export function fitArtwork(points,yaw,pitch,input) {
  if (!points.length) throw new Error('No artwork bounds');
  const {shape,edge,margin}=framingSettings(input), basis=cameraBasis(yaw,pitch);
  const axes=[basis.right,basis.up,basis.back];
  const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];
  for (const point of points) for(let i=0;i<3;i++) {
    const v=dot(point,axes[i]);
    lo[i]=Math.min(lo[i],v);hi[i]=Math.max(hi[i],v);
  }
  const middle=lo.map((v,i)=>(v+hi[i])/2);
  const centre=[0,1,2].map(i=>axes.reduce((sum,axis,j)=>sum+axis[i]*middle[j],0));
  // Retain a tiny guard band for antialiasing even at zero requested margin.
  const pad=1+2*Math.max(.005,margin/100);
  let w=Math.max(.05,hi[0]-lo[0])*pad, h=Math.max(.05,hi[1]-lo[1])*pad;
  const ratio=shape==='fit' ? w/h : Number(shape);
  const {width,height}=rasterDimensions(ratio,edge);
  const actual=width/height;
  if(w/h<actual) w=h*actual; else h=w/actual;
  const depth=hi[2]-lo[2],distance=Math.max(80,depth/2+Math.max(w,h)*1.5+5);
  return {width,height,halfWidth:w/2,halfHeight:h/2,centre,back:basis.back,distance,far:Math.max(500,distance+depth/2+10)};
}
