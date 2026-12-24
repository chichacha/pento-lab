// PentoFigure animation data, fixed-frame geometry and GIF encoding.
// Projects store compact editable snapshots, not base64 images.
export const MAX_FRAMES = 120;
const MAX_PIECES = 1000;
const LETTERS = 'FILNPTUVWXYZ';
const PALETTES = ['original','poster','sorbet','ocean','forest','neon','pencil'];
const BACKGROUNDS = ['white','paper','night','dark','none'];
const ASPECTS = ['fit','1','0.5625','1.7778'];
const DEFAULTS = {frameMs:400, pauseMs:1000, size:720, loop:true};

const numberIn = (value, min, max, fallback) => Number.isFinite(value)
  ? Math.max(min, Math.min(max, Math.round(value))) : fallback;
const pick = (value, choices, fallback) => choices.includes(value) ? value : fallback;

export function animationSettings(input = {}) {
  input = input || {};
  return {
    frameMs:Math.round(numberIn(input.frameMs,50,3000,DEFAULTS.frameMs) / 10) * 10,
    pauseMs:Math.round(numberIn(input.pauseMs,0,5000,DEFAULTS.pauseMs) / 10) * 10,
    size:pick(input.size,[480,720,1080],DEFAULTS.size),
    loop:typeof input.loop === 'boolean' ? input.loop : DEFAULTS.loop
  };
}
export const newAnimation = () => ({version:1, frames:[], settings:animationSettings()});

function presentation(input = {}) {
  input = input || {};
  return {
    colours:pick(input.colours, PALETTES, 'original'),
    bg:pick(input.bg, BACKGROUNDS, 'paper'),
    faces:typeof input.faces === 'boolean' ? input.faces : true,
    letters:typeof input.letters === 'boolean' ? input.letters : true,
    grid:typeof input.grid === 'boolean' ? input.grid : true,
    tilt:typeof input.tilt === 'boolean' ? input.tilt : false,
    shape:pick(input.shape, ASPECTS, 'fit'),
    px:numberIn(input.px,20,300,120)
  };
}

export function snapshotFrame(name, fig, settings) {
  const size = n => Number.isInteger(n) && n >= 1 && n <= 40;
  if (!fig || !size(fig.cols) || !size(fig.rows) || !Array.isArray(fig.pieces) || fig.pieces.length > MAX_PIECES) {
    throw new Error('Invalid animation frame');
  }
  const pieces = fig.pieces.map(p => {
    if (!p || typeof p.k !== 'string' || p.k.length !== 1 || !LETTERS.includes(p.k)
      || !Number.isInteger(p.rot) || p.rot < 0 || p.rot > 3
      || !Number.isFinite(p.x) || !Number.isFinite(p.y)
      || Math.abs(p.x) > 10000 || Math.abs(p.y) > 10000) throw new Error('Invalid animation frame');
    return {k:p.k, rot:p.rot, flip:!!p.flip, x:p.x, y:p.y};
  });
  return {name:typeof name === 'string' ? name.slice(0,256) : 'frame', fig:{cols:fig.cols,rows:fig.rows,pieces}, presentation:presentation(settings)};
}

// Missing animation is normal: projects saved before this feature have none.
export function readAnimation(input) {
  if (input == null) return newAnimation();
  if (input.version !== 1 || !Array.isArray(input.frames) || input.frames.length > MAX_FRAMES)
    throw new Error('Invalid animation data');
  return {version:1, frames:input.frames.map(f => {
    if (!f || typeof f !== 'object') throw new Error('Invalid animation frame');
    return snapshotFrame(f.name,f.fig,f.presentation);
  }), settings:animationSettings(input.settings)};
}

// Use the union of every frame's board and pieces, so scale and the world-space
// centre don't drift when a piece is added outside the board or the board grows.
export function animationLayout(frames, cellsOf, shape = 'fit', maxEdge = 720) {
  if (!frames.length) return null;
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const {fig,presentation:style} of frames) {
    let l=0,t=0,r=fig.cols,b=fig.rows;
    for (const p of fig.pieces) for (const [x,y] of cellsOf(p)) {
      l=Math.min(l,p.x+x); t=Math.min(t,p.y+y);
      r=Math.max(r,p.x+x+1); b=Math.max(b,p.y+y+1);
    }
    const margin = style.tilt ? .8 : .3;
    x0=Math.min(x0,l-margin); y0=Math.min(y0,t-margin);
    x1=Math.max(x1,r+margin); y1=Math.max(y1,b+margin);
  }
  let w=x1-x0,h=y1-y0;
  const ratio=ASPECTS.includes(shape) && shape!=='fit' ? Number(shape) : w/h;
  if (w/h < ratio) w=h*ratio; else h=w/ratio;
  const cx=(x0+x1)/2,cy=(y0+y1)/2,scale=maxEdge/Math.max(w,h);
  return {bounds:{x0:cx-w/2,y0:cy-h/2,x1:cx+w/2,y1:cy+h/2},
    width:Math.max(1,Math.round(w*scale)),height:Math.max(1,Math.round(h*scale))};
}

export function delayFor(index, count, settings) {
  return settings.frameMs + (index===count-1 ? settings.pauseMs : 0);
}

const loadEncoder = () => import('https://cdn.jsdelivr.net/npm/gifenc@1.0.3/+esm');

// renderPixels returns RGBA from a canvas with the fixed layout dimensions.
// Encode only one full RGBA frame at a time, to avoid accumulating large buffers.
export async function encodeAnimation({frames, layout, settings, renderPixels, progress=()=>{}, cancelled=()=>false, encoder=loadEncoder}) {
  if (!frames.length || !layout) throw new Error('No animation frames');
  const {GIFEncoder,quantize,applyPalette}=await encoder();
  const gif=GIFEncoder();
  for (let i=0;i<frames.length;i++) {
    if (cancelled()) return null;
    const rgba=renderPixels(frames[i],layout);
    const palette=quantize(rgba,256);
    const indexed=applyPalette(rgba,palette);
    gif.writeFrame(indexed,layout.width,layout.height,{
      palette,delay:delayFor(i,frames.length,settings),repeat:settings.loop?0:-1
    });
    progress(i+1,frames.length);
    await new Promise(resolve => setTimeout(resolve,0));
  }
  if (cancelled()) return null;
  gif.finish();
  return new Blob([gif.bytes()],{type:'image/gif'});
}
