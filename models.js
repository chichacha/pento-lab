import { THREE, IDS, reduced, $, json, model, createStage, makeTray } from './scene.js';
import { getDiscovery, discoveryPath } from './discoveries.js';

const stage = createStage($('stage'));
const DEFAULT_ELEVATION = Math.atan2(2.7, 25);
const MAX_ELEVATION = THREE.MathUtils.degToRad(85);
const CAMERA_DISTANCE = Math.hypot(2.7, 25);
const pivot = new THREE.Group();
stage.scene.add(pivot);
stage.renderer.domElement.tabIndex = 0;
Pento.set(stage.renderer.domElement, '3D character. Drag or use the arrow keys to orbit.', '3Dキャラクター。ドラッグまたは上下左右の矢印キーで視点を変えられます。', 'aria-label');

const board = createStage($('board'));
const tray = new THREE.Group();
tray.rotation.set(-.16, .12, 0);
board.scene.add(tray);
tray.add(makeTray(10, 6));
board.fit(11.5, 7.6);

const details = new Map();
const pieces = new Map();
const buttons = new Map();
let current = IDS.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'X';
let request = 0;
let angle = 0;
let elevation = DEFAULT_ELEVATION;
let sculptureSize = null;
let spinning = !reduced;
let drag = null;
let hovered = null;
let rotors = [];

function setSpin(value) {
  spinning = value;
  $('spin').setAttribute('aria-pressed', String(value));
  Pento.set($('spin'), value ? 'Stop spinning' : 'Auto-spin', value ? '回転を止める' : '自動で回す');
}
setSpin(spinning);
// Yaw turns the sculpture; elevation orbits the camera around its centre.
function setElevation(value) {
  elevation = THREE.MathUtils.clamp(value, -MAX_ELEVATION, MAX_ELEVATION);
  stage.camera.position.set(0, CAMERA_DISTANCE * Math.sin(elevation), CAMERA_DISTANCE * Math.cos(elevation));
  stage.camera.lookAt(0, 0, 0);

  if (!sculptureSize) return;
  // A yaw rotation can sweep out a circle of this radius. Project that
  // envelope into the camera's view to keep even tall figures and props
  // inside the frame when seen from above or below.
  const { x, y, z } = sculptureSize;
  const radial = Math.hypot(x / 2, z / 2);
  const projectedHeight = y * Math.abs(Math.cos(elevation)) +
    2 * radial * Math.abs(Math.sin(elevation));
  stage.fit(Math.max(2, radial * 2.35), Math.max(2, projectedHeight * 1.2));
}

function turnTo(value) {
  setSpin(false);
  angle = value;
  setElevation(DEFAULT_ELEVATION);
}

function showStatus(el, en, ja = en) {
  Pento.set(el, en, ja);
  el.hidden = !en;
}
function showInfo(id) {
  const d = details.get(id);
  $('stage-letter').textContent = id;
  $('shape').textContent = id;
  Pento.set($('name'), d?.name_en ?? id, d?.name_ja ?? id);
  $('english').textContent = d?.title_en ?? '';
  Pento.set($('quote'), d?.quote_en ?? '', d?.quote ?? '');
  Pento.set($('story'), d?.story_en ?? '', d?.story ?? '');
  // Discovery is a quiet story-specific link, not part of the public menu.
  const secret = getDiscovery(id);
  const entrance = $('discovery-link');
  entrance.hidden = !secret;
  if (secret) {
    const link = entrance.querySelector('a');
    link.href = discoveryPath(id);
    Pento.set(link, ...secret.title.map(title => title + ' →'));
  }
  $('orientations').textContent = d?.orientation_count ?? '—';
  document.documentElement.style.setProperty('--accent', d?.color ?? '#e3d9da');
  for (const [letter, button] of buttons) button.setAttribute('aria-pressed', String(letter === id));
}

async function show(id) {
  current = id;
  const token = ++request;
  history.replaceState(null, '', '#' + id);
  showInfo(id);
  pivot.clear();
  rotors = [];
  angle = 0;
  pivot.rotation.y = 0;
  sculptureSize = null;
  setElevation(DEFAULT_ELEVATION);
  showStatus($('model-status'), `Loading ${details.get(id)?.name_en ?? id}…`, `${details.get(id)?.name_ja ?? id} を読み込んでいます…`);

  try {
    const source = await model(id);
    if (token !== request) return;
    // Keep the cached GLB scene pristine. A displayed instance acquires a
    // centering parent and animated transforms, which must not affect the
    // next selection's world-space bounds or starting pose.
    const asset = source.clone(true);
    asset.updateMatrixWorld(true);
    const bounds = new THREE.Box3().setFromObject(asset);
    if (bounds.isEmpty()) throw new Error('Empty model: ' + id);
    const center = bounds.getCenter(new THREE.Vector3());
    const size = bounds.getSize(new THREE.Vector3());
    const offset = new THREE.Group();
    offset.position.copy(center).negate();
    offset.add(asset);
    pivot.add(offset);
    asset.traverse(node => {
      if (node.name.toLowerCase().startsWith('rotor')) rotors.push(node);
    });
    sculptureSize = size;
    setElevation(elevation);
    showStatus($('model-status'), '');
  } catch (error) {
    if (token !== request) return;
    console.error(error);
    showStatus($('model-status'), `Could not load ${id}.glb. Please choose the character again.`, `${id}.glb を読み込めませんでした。もう一度キャラクターを選んでください。`);
  }
}

function step(delta) {
  show(IDS[(IDS.indexOf(current) + delta + IDS.length) % IDS.length]);
}
$('prev').onclick = () => step(-1);
$('next').onclick = () => step(1);
$('front').onclick = () => turnTo(0);
$('back').onclick = () => turnTo(Math.PI);
$('spin').onclick = () => setSpin(!spinning);
addEventListener('hashchange', () => {
  const id = location.hash.slice(1);
  if (IDS.includes(id) && id !== current) show(id);
});

const canvas = stage.renderer.domElement;
canvas.addEventListener('pointerdown', event => {
  if (event.button !== 0 || drag !== null) return;
  setSpin(false);
  drag = { id:event.pointerId, x:event.clientX, y:event.clientY };
  canvas.setPointerCapture(event.pointerId);
});
canvas.addEventListener('pointermove', event => {
  if (drag?.id !== event.pointerId) return;
  angle += (event.clientX - drag.x) * .015;
  setElevation(elevation + (event.clientY - drag.y) * .012);
  drag.x = event.clientX;
  drag.y = event.clientY;
});
for (const type of ['pointerup','pointercancel','lostpointercapture']) {
  canvas.addEventListener(type, event => { if (drag?.id === event.pointerId) drag = null; });
}
canvas.addEventListener('keydown', event => {
  if (!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key)) return;
  event.preventDefault();
  setSpin(false);
  if (event.key === 'Home') turnTo(0);
  else if (event.key === 'End') turnTo(Math.PI);
  else if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
    setElevation(elevation + (event.key === 'ArrowUp' ? .18 : -.18));
  } else {
    angle += event.key === 'ArrowLeft' ? -.26 : .26;
  }
});

// Character data is the only source for labels, colours and story copy.
for (const id of IDS) {
  const b = document.createElement('button');
  b.type = 'button';
  b.textContent = id;
  b.setAttribute('aria-label', id);
  b.style.setProperty('--chip', '#f0e7df');
  b.onclick = () => show(id);
  buttons.set(id, b);
  $('picker').append(b);
}
json('characters.json').then(list => {
  for (const d of list) {
    details.set(d.shape, d);
    const b = buttons.get(d.shape);
    if (!b) continue;
    b.style.setProperty('--chip', d.color);
    Pento.set(b, `${d.shape} ${d.name_en}`, `${d.shape} ${d.name_ja}`, 'aria-label');
    Pento.set(b, d.name_en, d.name_ja, 'title');
  }
  showInfo(current);
}).catch(error => {
  console.error(error);
  Pento.set($('story'), 'Could not load the character stories.', 'キャラクターのお話を読み込めませんでした。');
});

model('puzzle').then(asset => {
  // The original export contains board-space pieces at the correct positions.
  for (const id of IDS) {
    const piece = asset.getObjectByName('piece_' + id);
    if (!piece) throw new Error('Missing piece_' + id);
    pieces.set(id, { piece, baseZ:piece.position.z });
    piece.userData.characterId = id;
  }
  tray.add(asset);
  showStatus($('board-status'), '');
}).catch(error => {
  console.error(error);
  pieces.clear();
  showStatus($('board-status'), 'Could not load the board. Choose a character using the letters below.', '盤面を読み込めませんでした。下の文字から選んでください。');
});

const ray = new THREE.Raycaster();
function pick(event) {
  if (!pieces.size) return null;
  const rect = board.renderer.domElement.getBoundingClientRect();
  const pointer = new THREE.Vector2(
    (event.clientX - rect.left) / rect.width * 2 - 1,
    -(event.clientY - rect.top) / rect.height * 2 + 1
  );
  ray.setFromCamera(pointer, board.camera);
  const hits = ray.intersectObjects([...pieces.values()].map(p => p.piece), true);
  let hit = hits[0]?.object;
  while (hit && !hit.userData.characterId) hit = hit.parent;
  return hit?.userData.characterId ?? null;
}
$('board').addEventListener('pointermove', e => { hovered = pick(e); });
$('board').addEventListener('pointerleave', () => { hovered = null; });
$('board').addEventListener('click', e => { const id = pick(e); if (id) show(id); });

show(current);
const clock = new THREE.Clock();
stage.renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), .05);
  if (document.hidden) return;
  if (spinning && drag === null) angle += dt * .65;
  pivot.rotation.y = angle;
  if (!reduced && spinning) for (const rotor of rotors) rotor.rotation.y += dt * 9;
  for (const [id, { piece, baseZ }] of pieces) {
    const target = baseZ + (id === current ? .85 : id === hovered ? .28 : 0);
    piece.position.z = reduced ? target : THREE.MathUtils.lerp(piece.position.z, target, 1 - Math.exp(-10 * dt));
  }
  stage.renderer.render(stage.scene, stage.camera);
  board.renderer.render(board.scene, board.camera);
});
