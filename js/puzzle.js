import { THREE, IDS, reduced, $, json, model, prop, displayAsset, createStage, makeTray } from './scene.js';

const stage = createStage($('stage'));
const board = new THREE.Group();
board.rotation.set(-.12, .07, 0);
stage.scene.add(board);
const exhibit = $('stage').closest('.puzzle-exhibit');
const narrow = matchMedia('(max-width: 700px)');

const pieces = new Map();
let hints = [], shapes = {}, names = {}, current = 0, tray;
let diceStage = null, dice = null, rollStart = null;
let bigDice = [], rolling = null, next = null;
const diceHome = { x: 0, y: 0 };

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

// Every piece keeps its five cells as [x, y] from its own top-left corner, face
// first and letter last. `at` is that corner's [column, row] on the board, or
// null while the piece waits outside. Nothing here knows the answer: a hint is
// finished when all twelve pieces fit, and any way of fitting them counts.
const size = cells => [Math.max(...cells.map(c => c[0])) + 1, Math.max(...cells.map(c => c[1])) + 1];
const corner = cells => {
  const x = Math.min(...cells.map(c => c[0])), y = Math.min(...cells.map(c => c[1]));
  return { at: [x, y], cells: cells.map(c => [c[0] - x, c[1] - y]) };
};
const turned = cells => { const h = size(cells)[1]; return cells.map(([x, y]) => [h - 1 - y, x]); };
const flipped = cells => { const w = size(cells)[0]; return cells.map(([x, y]) => [w - 1 - x, y]); };

let origin = [0, 0], selected = null, drag = null, won = false, wonAt = 0;
const loose = () => [...pieces.values()].filter(p => !p.fixed);
const nameOf = (p, language) => names[p.id]?.['name_' + language] ?? p.id;

function fits(piece, [col, row]) {
  const taken = new Set();
  for (const p of pieces.values()) {
    if (p !== piece && p.at) for (const [x, y] of p.cells) taken.add((p.at[1] + y) * 10 + p.at[0] + x);
  }
  return piece.cells.every(([x, y]) => {
    const c = col + x, r = row + y;
    return c >= 0 && c < 10 && r >= 0 && r < 6 && !taken.has(r * 10 + c);
  });
}

// Board position of a piece's centre, and the nearest free place to a centre.
function centre(piece, [col, row]) {
  const [w, h] = size(piece.cells);
  return [origin[0] + col + (w - 1) / 2 - 4.5, origin[1] + 2.5 - row - (h - 1) / 2];
}
function nearest(piece, x, y, reach) {
  const [w, h] = size(piece.cells);
  let best = null, distance = reach;
  for (let col = 0; col <= 10 - w; col++) for (let row = 0; row <= 6 - h; row++) {
    const [cx, cy] = centre(piece, [col, row]), d = Math.hypot(cx - x, cy - y);
    if (d < distance && fits(piece, [col, row])) { best = [col, row]; distance = d; }
  }
  return best;
}

// Board on the left on larger screens; above the loose pieces on phones.
// This only sets where pieces should be. animate() moves them there.
function layout(jump = false) {
  if (!hints.length) return;
  const mobile = narrow.matches;
  const [width, height] = mobile ? [12, 16.9] : [21, 9.8]; // Keep in step with .hint-stage.
  origin = won ? [0, .9] : mobile ? [0, 4.8] : [-4.8, .9]; // A finished board takes the middle.
  const home = mobile ? { x: [-3.7, 0, 3.7], y: [-.15, -3.5], scale: .60 }
                      : { x: [3.0, 6.7], y: [3.1, 0, -3.1], scale: .57 };
  if (jump || reduced) tray.position.set(...origin, 0);
  stage.fit(width, height);
  diceHome.x = origin[0];
  diceHome.y = mobile ? -6.9 : -3.55;
  $('dice-door').style.left = (diceHome.x / width + .5) * 100 + '%';
  $('dice-door').style.top = (.5 - diceHome.y / height) * 100 + '%';
  for (const p of pieces.values()) {
    const [w, h] = size(p.cells);
    p.to = p.cells.map(([x, y]) => [x - (w - 1) / 2, (h - 1) / 2 - y]);
    const spot = p.hover || p.at;
    if (drag?.piece === p) {
      const snap = drag.spot && centre(p, drag.spot);
      p.target.set(...(snap || [drag.x, drag.y]), snap ? .7 : 1.6);
      p.size = 1;
    } else if (spot) {
      p.target.set(...centre(p, spot), p.hover ? 1.2 : 0);
      p.size = 1;
    } else {
      p.target.set(home.x[p.slot % home.x.length], home.y[Math.floor(p.slot / home.x.length)], 0);
      p.size = home.scale * (p === selected ? 1.14 : 1);
    }
    if (jump || reduced) settle(p, 1);
  }
}
function settle(p, amount) {
  p.now.lerp(p.target, amount);
  p.group.position.copy(p.now);
  p.group.scale.setScalar(p.group.scale.x + (p.size - p.group.scale.x) * amount);
  p.to.forEach(([x, y], i) => {
    const cube = p.group.children[i].position;
    cube.set(cube.x + (x - cube.x) * amount, cube.y + (y - cube.y) * amount, 0);
  });
}
let last = 0;
function animate(now) {
  const amount = 1 - Math.exp(-Math.min(.1, (now - last) / 1000) * 20);
  last = now;
  tray.position.lerp(point.set(...origin, 0), amount);
  let order = 0;
  for (const p of pieces.values()) {
    settle(p, amount);
    // Everyone jumps twice, one after another, when the board is full.
    const t = (now - wonAt - 250 - order++ * 70) / 420;
    if (won && !reduced && t > 0 && t < 2) p.group.position.y += Math.abs(Math.sin(Math.PI * t)) * (t < 1 ? .55 : .28);
  }
}

const say = (en, ja) => Pento.set($('hint-status'), en, ja);
const tip = () => say('Drag a friend onto the board. Tap to turn them.', '仲間をボードまで動かそう。タップすると向きが変わるよ。');

function refresh() {
  for (const p of loose()) {
    p.chip.setAttribute('aria-pressed', String(p === selected));
    p.chip.classList.toggle('is-placed', !!p.at);
    const done = p.at ? ' ✓' : '';
    Pento.set(p.chip.lastChild, nameOf(p, 'en') + done, nameOf(p, 'ja') + done);
    p.chip.disabled = won;
  }
  $('turn').disabled = $('flip').disabled = !selected || won;
  $('again').disabled = !loose().some(p => p.at);
  layout();
}
function select(piece) {
  if (selected && selected !== piece) selected.hover = null;
  selected = piece;
  refresh();
}
function place(piece, at) {
  piece.hover = null;
  piece.at = at;
  const left = loose().filter(p => !p.at).length;
  if (!left) {
    won = true;
    wonAt = performance.now();
    selected = null;
    say('You did it! All twelve friends found their places. 🎉', 'できた！　12人みんな、自分の場所を見つけたよ。🎉');
    Pento.set($('hint-app-text'), 'Want more puzzles?', 'もっとパズルで遊びたくなった？');
  } else if (at) {
    say(`${nameOf(piece, 'en')} fits! ${left} to go.`, `${nameOf(piece, 'ja')}、ぴったり！　あと${left}個。`);
  }
  refresh();
  if (won && exhibit.classList.contains('uses-keys')) $('random').focus({ preventScroll: true });
}
function change(how) {
  const p = selected;
  if (!p || won) return;
  const spot = p.at && centre(p, p.at);
  p.cells = how(p.cells);
  if (p.hover) hoverAt(p, p.hover);
  else if (p.at) {
    p.at = nearest(p, ...spot, 1.1);
    if (!p.at) say(`${nameOf(p, 'en')} doesn't fit there that way round.`, `${nameOf(p, 'ja')}、その向きだと入らないみたい。`);
  }
  refresh();
}

// A mouse or a finger: drag to move, tap to turn.
const canvas = stage.renderer.domElement;
const ray = new THREE.Raycaster(), face = new THREE.Plane(), point = new THREE.Vector3();
function boardPoint(event) {
  const r = canvas.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2((event.clientX - r.left) / r.width * 2 - 1, 1 - (event.clientY - r.top) / r.height * 2), stage.camera);
  board.updateMatrixWorld();
  face.set(new THREE.Vector3(0, 0, 1), -.5).applyMatrix4(board.matrixWorld);
  return ray.ray.intersectPlane(face, point) && board.worldToLocal(point);
}
function pick(event) {
  const at = won || next !== null || !hints.length ? null : boardPoint(event);
  if (!at) return null;
  let found = null, distance = Infinity;
  for (const p of loose()) {
    const reach = p.at ? .55 : event.pointerType === 'mouse' ? .5 : .85;
    for (const [x, y] of p.to) {
      const d = Math.hypot(p.target.x + x * p.size - at.x, p.target.y + y * p.size - at.y);
      if (d < reach && d < distance) { found = p; distance = d; }
    }
  }
  return found;
}
canvas.addEventListener('pointerdown', event => {
  if (drag || !event.isPrimary || event.button) return;
  const piece = pick(event);
  if (!piece) return;
  const at = boardPoint(event);
  select(piece);
  piece.hover = null;
  drag = { piece, pointer: event.pointerId, touch: event.pointerType !== 'mouse', moved: false, spot: piece.at,
    startX: event.clientX, startY: event.clientY, x: piece.target.x, y: piece.target.y,
    // Keep hold of the same part of the piece, even as it grows to full size.
    dx: (piece.target.x - at.x) / piece.size, dy: (piece.target.y - at.y) / piece.size };
  canvas.setPointerCapture(event.pointerId);
  canvas.style.cursor = 'grabbing';
});
canvas.addEventListener('pointermove', event => {
  if (!drag) {
    if (event.pointerType === 'mouse') canvas.style.cursor = pick(event) ? 'grab' : '';
    return;
  }
  if (event.pointerId !== drag.pointer) return;
  if (!drag.moved && Math.hypot(event.clientX - drag.startX, event.clientY - drag.startY) < (drag.touch ? 10 : 5)) return;
  drag.moved = true;
  drag.piece.at = null;
  const at = boardPoint(event);
  drag.x = at.x + drag.dx;
  drag.y = at.y + drag.dy + (drag.touch ? 1.1 : 0); // Show the piece above the finger.
  drag.spot = nearest(drag.piece, drag.x, drag.y, .8);
  layout();
});
function release(event, cancelled) {
  if (!drag || event.pointerId !== drag.pointer) return;
  const { piece, moved, spot } = drag;
  drag = null;
  canvas.style.cursor = '';
  if (moved) {
    if (!cancelled && spot) place(piece, spot);
    else { piece.at = null; tip(); refresh(); }
  } else if (!cancelled) change(turned);
  if (!won) piece.chip.focus({ preventScroll: true });
}
canvas.addEventListener('pointerup', event => release(event, false));
canvas.addEventListener('pointercancel', event => release(event, true));
// The page still scrolls from the empty parts of the picture.
canvas.addEventListener('touchstart', event => { if (drag) event.preventDefault(); }, { passive: false });

// Keyboard help and focus rings are only for people using the keyboard.
addEventListener('keydown', () => exhibit.classList.add('uses-keys'), true);
addEventListener('pointerdown', () => exhibit.classList.remove('uses-keys'), true);

// Keyboard: choose a friend's name, then arrows, R, F, Enter and Escape.
function hoverAt(piece, [col, row]) {
  const [w, h] = size(piece.cells);
  piece.hover = [Math.max(0, Math.min(10 - w, col)), Math.max(0, Math.min(6 - h, row))];
  const [c, r] = piece.hover, ok = fits(piece, piece.hover);
  say(`Column ${c + 1}, row ${r + 1}: ${ok ? 'fits. Press Enter.' : "doesn't fit here."}`,
    `左から${c + 1}、上から${r + 1}：${ok ? '入るよ。Enterで置こう。' : 'ここには入らないよ。'}`);
}
const arrows = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
$('hint-pieces').addEventListener('keydown', event => {
  const piece = loose().find(p => p.chip === event.target);
  if (!piece || won || drag || event.ctrlKey || event.metaKey || event.altKey) return;
  const key = event.key.toLowerCase(), step = arrows[event.key];
  if (!step && !['r', 'f', 'escape'].includes(key) && !((key === 'enter' || key === ' ') && piece.hover)) return;
  event.preventDefault();
  if (selected !== piece) select(piece);
  if (step) {
    const from = piece.hover || piece.at;
    piece.at = null;
    hoverAt(piece, from ? [from[0] + step[0], from[1] + step[1]] : [4, 2]);
  } else if (key === 'r') return change(turned);
  else if (key === 'f') return change(flipped);
  else if (key === 'escape') { piece.hover = piece.at = null; tip(); }
  else if (fits(piece, piece.hover)) return place(piece, piece.hover);
  refresh();
});
$('turn').onclick = () => change(turned);
$('flip').onclick = () => change(flipped);
$('again').onclick = () => show(current);

function show(index, jump = true) {
  current = index;
  next = null;
  selected = drag = null;
  won = false;
  const placed = new Map(hints[current].placed.map(p => [p.id, p.cells]));
  let slot = 0;
  $('hint-pieces').replaceChildren();
  for (const p of pieces.values()) {
    const cells = placed.get(p.id);
    p.fixed = !!cells;
    p.hover = null;
    const start = corner(cells ? cells.map(c => [c % 10, Math.floor(c / 10)]) : shapes[p.id]);
    p.cells = start.cells;
    p.at = cells ? start.at : null;
    if (p.fixed) continue;
    p.slot = slot++;
    p.chip = document.createElement('button');
    p.chip.type = 'button';
    const dot = document.createElement('span');
    dot.className = 'hint-dot';
    dot.style.background = names[p.id]?.color ?? '';
    p.chip.append(dot, document.createElement('span'));
    p.chip.setAttribute('aria-describedby', 'hint-keys');
    p.chip.onclick = () => select(p);
    $('hint-pieces').append(p.chip);
  }
  Pento.set($('hint-number'), `Hint ${current + 1} of ${hints.length}`, `ヒント ${current + 1} / ${hints.length}`);
  Pento.set($('hint-app-text'), 'Ready for the full puzzle?', 'パズルの続きはアプリで！');
  // The address always names this hint, so it can be saved or sent to a friend.
  history.replaceState(null, '', '#' + (current + 1));
  tip();
  refresh();
  if (jump) layout(true);
}
function fromAddress() {
  const n = Number(location.hash.slice(1));
  return Number.isInteger(n) && n >= 1 && n <= hints.length ? n - 1 : -1;
}
function shuffle() {
  if (!hints.length || rolling !== null) return;
  // Uniformly choose another hint. Never advance into a full layout.
  const index = (current + 1 + Math.floor(Math.random() * (hints.length - 1))) % hints.length;
  if (reduced || !bigDice.length) return show(index);
  next = index;
  rolling = rollStart = performance.now();
}

// The dice sit under the board, faces forward. On a roll they grow, swing
// left, tumble over the board (the pieces change places there) and come home.
const rollTime = 1300;
function moveDice(now) {
  if (!bigDice.length) return;
  const t = rolling === null ? 1 : Math.min(1, (now - rolling) / rollTime);
  if (t >= .5 && next !== null) show(next, false);
  const door = $('dice-door'), { x, y } = diceHome;
  const hello = t === 1 && door.matches(':hover, :focus-visible');
  bigDice.forEach((die, i) => {
    const way = Math.max(0, Math.min(1, t * 1.1 - i * .1)); // The second one follows.
    const away = Math.sin(Math.PI * way), side = i ? 1 : -1;
    const turns = way * way * (3 - 2 * way) * Math.PI * 2;
    die.position.set(
      (x + side * 1.15) * (1 - away) - stage.camera.right * .72 * Math.sin(2 * Math.PI * way),
      y + (origin[1] - side * 1.5 - y) * away + (hello ? .12 : 0), 6 * away);
    die.scale.setScalar(.58 + .42 * away);
    die.rotation.set(.3 + turns, side * -.28 + turns * 2, side * (-.05 - turns));
  });
  if (t === 1) rolling = null;
  door.classList.toggle('is-away', t < 1);
}
$('random').onclick = shuffle;
narrow.addEventListener('change', () => layout(true));
addEventListener('hashchange', () => { if (fromAddress() >= 0) show(fromAddress()); });

// Retain the original optional 3D dice and its non-WebGL fallback.
async function loadDice() {
  try {
    const source = await prop('dice');
    // The model holds a pair. Separate them so each can tumble on its own.
    let pair = source;
    while (pair.children.length === 1) pair = pair.children[0];
    bigDice = pair.children.map(die => {
      const forward = die.clone();
      forward.quaternion.identity(); // Smile at the visitor.
      const big = new THREE.Group();
      big.add(displayAsset(forward, 5));
      stage.scene.add(big);
      return big;
    });
    $('dice-door').hidden = false;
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
  const [kit, file, friends] = await Promise.all([model('kit'), json('models/hints.json'), json('characters.json')]);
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
    pieces.set(id, { id, group, now: new THREE.Vector3(), target: new THREE.Vector3(), size: 1 });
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
  for (const friend of friends) names[friend.shape] = friend;
  show(fromAddress() >= 0 ? fromAddress() : Math.floor(Math.random() * hints.length));
  $('status').hidden = true;
  $('random').disabled = false;
  void loadDice();
} catch (error) {
  console.error(error);
  Pento.set($('status'), 'Could not load the hint gallery. Please try again.', 'ヒントギャラリーを読み込めませんでした。もう一度お試しください。');
}

stage.renderer.setAnimationLoop(() => {
  if (document.hidden) return;
  if (hints.length) { moveDice(performance.now()); animate(performance.now()); }
  stage.renderer.render(stage.scene, stage.camera);
  drawDice(performance.now());
});
