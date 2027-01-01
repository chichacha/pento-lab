import { THREE, IDS, reduced, $, json, model, prop, displayAsset, createStage, makeTray } from './scene.js';

const stage = createStage($('stage'));
const board = new THREE.Group();
board.rotation.set(-.12, .07, 0);
stage.scene.add(board);
const narrow = matchMedia('(max-width: 700px)');

const pieces = new Map();
let hints = [], shapes = {}, current = 0, tray;
let diceStage = null, dice = null, rollStart = null;

// The public hint file contains exactly six placed pieces per board and
// independent shape templates, never the missing pieces' solution positions.
function validate(file) {
  if (file.width !== 10 || file.height !== 6 || !Array.isArray(file.hints) || file.hints.length < 2
      || !file.shapes || Object.keys(file.shapes).length !== IDS.length) throw new Error('Invalid hint file');
  for (const id of IDS) {
    const shape = file.shapes[id];
    if (!Array.isArray(shape) || shape.length !== 5 || !shape.every(point =>
      Array.isArray(point) && point.length === 2 && point.every(n => Number.isInteger(n) && n >= 0 && n <= 4))
      || new Set(shape.map(point => point.join(','))).size !== 5) throw new Error('Invalid loose shape');
  }
  const seen = new Set();
  for (const hint of file.hints) {
    if (!Array.isArray(hint.placed) || hint.placed.length !== 6) throw new Error('Expected six placed pieces');
    const ids = new Set(), cells = new Set();
    for (const p of hint.placed) {
      if (!IDS.includes(p.id) || ids.has(p.id) || !Array.isArray(p.cells) || p.cells.length !== 5)
        throw new Error('Invalid placed piece');
      ids.add(p.id);
      for (const cell of p.cells) {
        if (!Number.isInteger(cell) || cell < 0 || cell >= 60 || cells.has(cell)) throw new Error('Invalid hint cell');
        cells.add(cell);
      }
    }
    const key = JSON.stringify([...hint.placed].sort((a, b) => a.id.localeCompare(b.id)));
    if (seen.has(key)) throw new Error('Duplicate hint');
    seen.add(key);
  }
}

// Board on the left on larger screens; above the loose pieces on phones.
function layout() {
  if (!hints.length) return;
  const mobile = narrow.matches;
  const bx = mobile ? 0 : -4.8, by = mobile ? 3.5 : 0;
  const loose = mobile ? { x: [-3.7, 0, 3.7], y: [-1.45, -4.8], scale: .60 }
                       : { x: [3.0, 6.7], y: [3.1, 0, -3.1], scale: .57 };
  tray.position.set(bx, by, 0);
  stage.fit(mobile ? 12 : 21, mobile ? 14.3 : 9.8);
  const placed = new Map(hints[current].placed.map(p => [p.id, p.cells]));
  let slot = 0;
  for (const id of IDS) {
    const group = pieces.get(id);
    const cells = placed.get(id);
    if (cells) {
      group.position.set(bx, by, 0);
      group.scale.setScalar(1);
      cells.forEach((cell, i) => group.children[i].position.set(cell % 10 - 4.5, 2.5 - Math.floor(cell / 10), 0));
    } else {
      // Loose pieces have their own canonical orientation, unrelated to the
      // hidden half of the selected hint. They are centered in separate slots.
      const xy = shapes[id], cx = (Math.min(...xy.map(p => p[0])) + Math.max(...xy.map(p => p[0]))) / 2;
      const cy = (Math.min(...xy.map(p => p[1])) + Math.max(...xy.map(p => p[1]))) / 2;
      group.position.set(loose.x[slot % loose.x.length], loose.y[Math.floor(slot / loose.x.length)], 0);
      group.scale.setScalar(loose.scale);
      xy.forEach(([x, y], i) => group.children[i].position.set(x - cx, cy - y, 0));
      slot++;
    }
  }
  const missing = IDS.filter(id => !placed.has(id)).join(', ');
  Pento.set($('hint-status'), 'Pieces left to place: ' + missing, '残りのピース：' + missing);
}

function shuffle() {
  if (!hints.length) return;
  // Uniformly choose another hint. Never advance into a full layout.
  current = (current + 1 + Math.floor(Math.random() * (hints.length - 1))) % hints.length;
  layout();
  if (dice && !reduced) rollStart = performance.now();
}
$('random').onclick = shuffle;
narrow.addEventListener('change', layout);

// Retain the original optional 3D dice and its non-WebGL fallback.
async function loadDice() {
  try {
    const source = await prop('dice');
    const preview = createStage($('dice-preview'));
    const instance = displayAsset(source, 1.7);
    instance.rotation.set(.35, -.45, .15);
    preview.scene.add(instance);
    preview.fit(1.85, 1.5);
    diceStage = preview;
    dice = instance;
    $('dice-fallback').hidden = true;
  } catch (error) {
    console.warn('Optional dice preview could not load:', error);
  }
}
function drawDice(now) {
  if (!diceStage || !dice) return;
  if (rollStart !== null) {
    const progress = Math.min(1, (now - rollStart) / 680);
    const t = 1 - Math.pow(1 - progress, 3);
    dice.rotation.set(.35 + t * Math.PI * 4, -.45 + t * Math.PI * 2, .15 + Math.sin(Math.PI * t) * .8);
    if (progress === 1) rollStart = null;
  }
  diceStage.renderer.render(diceStage.scene, diceStage.camera);
}

try {
  const [kit, file] = await Promise.all([model('kit'), json('models/hints.json')]);
  validate(file);
  const part = name => {
    const original = kit.getObjectByName(name);
    if (!original) throw new Error('Missing ' + name + ' in kit.glb');
    return original.clone(true);
  };
  // Keep the original five-cube identities, face (first) and letter (last).
  for (const id of IDS) {
    const group = new THREE.Group();
    const cubes = Array.from({length: 5}, () => part('cube_' + id));
    cubes[0].add(part('face_' + id));
    cubes[4].add(part('letter_' + id));
    group.add(...cubes);
    board.add(group);
    pieces.set(id, group);
  }
  tray = new THREE.Group();
  tray.add(makeTray(10, 6));
  // Subtle cell guides are visible only in the gaps.
  const points = [];
  for (let x = -5; x <= 5; x++) points.push(x,-3,-.54, x,3,-.54);
  for (let y = -3; y <= 3; y++) points.push(-5,y,-.54, 5,y,-.54);
  const grid = new THREE.BufferGeometry();
  grid.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
  tray.add(new THREE.LineSegments(grid, new THREE.LineBasicMaterial({color:0xa59589, transparent:true, opacity:.5})));
  board.add(tray);

  hints = file.hints;
  shapes = file.shapes;
  current = Math.floor(Math.random() * hints.length);
  layout();
  $('status').hidden = true;
  $('random').disabled = false;
  void loadDice();
} catch (error) {
  console.error(error);
  Pento.set($('status'), 'Could not load the hint gallery. Please try again.', 'ヒントギャラリーを読み込めませんでした。もう一度お試しください。');
}

stage.renderer.setAnimationLoop(() => {
  if (document.hidden) return;
  stage.renderer.render(stage.scene, stage.camera);
  drawDice(performance.now());
});
