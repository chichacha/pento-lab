// Collision-safe placement on the integer PentoStack cell grid.
export const MAX_STACK_HEIGHT=200;
const key=c=>c.join(',');
export function pieceAnchor(cells){
  return [0,1,2].map(i=>Math.min(...cells.map(c=>c[i])));
}
export function shapeExtent(shape,i){
  return Math.max(...shape.map(c=>c[i]))+1;
}
export function positionedCells(shape,anchor){
  return shape.map(c=>c.map((v,i)=>v+anchor[i]));
}
export function cellsFit(cells,used,width,depth){
  return cells.every(([x,y,z])=>[x,y,z].every(Number.isInteger)&&x>=0&&y>=0&&z>=0&&
    x<width&&z<depth&&y<MAX_STACK_HEIGHT&&!used.has(key([x,y,z])));
}
// Map a pointer column to a bottom-left footprint anchor, as in the drop tool.
export function anchorForColumn(shape,column,width,depth){
  const w=shapeExtent(shape,0),d=shapeExtent(shape,2);
  if(w>width||d>depth)return null;
  const clamp=(v,max)=>Math.max(0,Math.min(max,v));
  return [clamp(column[0]-Math.floor((w-1)/2),width-w),
    clamp(column[1]-Math.floor((d-1)/2),depth-d)];
}
export function directPlacement(shape,anchor,fig){
  const cells=positionedCells(shape,anchor);
  const used=new Set(fig.pieces.flatMap(p=>p.cells.map(key)));
  return {cells,valid:cellsFit(cells,used,fig.width,fig.depth)};
}
export function dropFromAbove(shape,column,fig){
  const anchor=anchorForColumn(shape,column,fig.width,fig.depth);
  if(!anchor)return null;
  const [x,z]=anchor,used=new Set(fig.pieces.flatMap(p=>p.cells.map(key)));
  const at=y=>positionedCells(shape,[x,y,z]);
  let y=0;
  for(const p of fig.pieces)for(const c of p.cells)y=Math.max(y,c[1]+1);
  // Check the whole vertical path, not just the final position.
  while(y>0&&cellsFit(at(y-1),used,fig.width,fig.depth))y--;
  const cells=at(y);
  return cellsFit(cells,used,fig.width,fig.depth)?cells:null;
}
