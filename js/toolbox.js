import { THREE, $, json, prop, displayAsset, createStage } from './scene.js';
import { motionEnvelope, projectedEnvelope } from './toolbox-framing.js';
import { createDiceGame } from './dice-game.js?v=3';
import { getDiscovery, discoveryPath } from './discoveries.js';

const from = new URLSearchParams(location.search).get('from');
if (getDiscovery(from) && from !== 'X') {
  const back = $('tool-discovery-back');
  back.href = discoveryPath(from);
  Pento.set(back, 'Back to the discovery →', 'はっけんにもどる →');
}

// The prop registry contains just names and model references.
const buttons = new Map();
const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
let tools = [], current = 0, request = 0;
let stage = null, pivot = null;
const pointers = new Map();
const envelopes = new Map();
let envelope = null;
let yaw = 0, pitch = 0;
let mixer = null, action = null, animationRoot = null, playing = false;
const status = $('tool-status');

function showStatus(en, ja = en) {
  Pento.set(status, en, ja);
  status.hidden = !en;
}

function setPlaying(value) {
  playing = Boolean(value && action);
  if (action) action.paused = !playing;
  const button = $('tool-play');
  button.disabled = !action;
  button.setAttribute('aria-pressed', String(playing));
  Pento.set(button, playing ? 'Pause animation' : 'Play animation', playing ? 'とめる' : 'うごかす');
}
function releaseAnimation() {
  if (mixer && animationRoot) {
    mixer.stopAllAction();
    mixer.uncacheRoot(animationRoot);
  }
  mixer = null;
  action = null;
  animationRoot = null;
  setPlaying(false);
}
// Orthographic zoom changes only the viewer, not the source GLB or animation.
const MIN_ZOOM = .65, MAX_ZOOM = 4;
const FRAME_MARGIN = 1.14;
function fitView() {
  if (!stage || !pivot) return;
  if (!envelope) {
    stage.camera.position.set(0, 0, 25);
    stage.camera.lookAt(0, 0, 0);
    stage.fit(3.6, 3.6);
    return;
  }
  // Center on the full authored motion at this viewing angle, not on the
  // current animation frame. The camera is stable while the tool performs.
  const frame = projectedEnvelope(envelope, pivot.rotation);
  stage.camera.position.set(frame.centerX, frame.centerY, 25);
  stage.camera.lookAt(frame.centerX, frame.centerY, 0);
  stage.fit(frame.width * FRAME_MARGIN, frame.height * FRAME_MARGIN);
}
function setZoom(value) {
  if (!stage || !Number.isFinite(value)) return;
  stage.camera.zoom = THREE.MathUtils.clamp(value, MIN_ZOOM, MAX_ZOOM);
  stage.camera.updateProjectionMatrix();
}
function zoomBy(factor) {
  setZoom(stage.camera.zoom * factor);
}
function reset() {
  yaw = .35;
  pitch = -.22;
  if (pivot) pivot.rotation.set(pitch, yaw, 0, 'YXZ');
  fitView();
  setZoom(1);
}
function rotate(dx, dy) {
  yaw += dx;
  pitch = THREE.MathUtils.clamp(pitch + dy, -Math.PI / 2, Math.PI / 2);
  pivot.rotation.set(pitch, yaw, 0, 'YXZ');
  fitView();
}
function initStage() {
  try {
    stage = createStage($('tool-stage'));
    pivot = new THREE.Group();
    stage.scene.add(pivot);
    stage.fit(3.6, 3.6);
    reset();
    const canvas = stage.renderer.domElement;
    canvas.tabIndex = 0;
    Pento.set(canvas,
      '3D tool. Drag or use arrow keys to orbit. Scroll, pinch, or use plus and minus keys to zoom. Home resets the view.',
      '3Dのどうぐ。ドラッグややじるしキーでまわせます。スクロール、ピンチ、プラス・マイナスキーでおおきさをかえられます。Homeキーでもとのむきにもどります。',
      'aria-label');
    const pinchDistance = () => {
      const [a, b] = pointers.values();
      return a && b ? Math.hypot(a.x - b.x, a.y - b.y) : 0;
    };
    canvas.addEventListener('pointerdown', event => {
      if (event.button !== 0 || pointers.size >= 2) return;
      pointers.set(event.pointerId, {x: event.clientX, y: event.clientY});
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener('pointermove', event => {
      const prior = pointers.get(event.pointerId);
      if (!prior) return;
      const distance = pinchDistance();
      pointers.set(event.pointerId, {x: event.clientX, y: event.clientY});
      if (pointers.size === 2) {
        const nextDistance = pinchDistance();
        if (distance > 1 && nextDistance > 1) zoomBy(nextDistance / distance);
      } else {
        rotate((event.clientX - prior.x) * .013, (event.clientY - prior.y) * .013);
      }
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      canvas.addEventListener(type, event => pointers.delete(event.pointerId));
    }
    canvas.addEventListener('wheel', event => {
      // Capture the wheel only inside the viewer; the rest of the page scrolls normally.
      event.preventDefault();
      const pixels = event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? canvas.clientHeight : 1);
      zoomBy(Math.exp(THREE.MathUtils.clamp(-pixels * .002, -1, 1)));
    }, {passive: false});
    canvas.addEventListener('keydown', event => {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      const moves = {ArrowLeft: [-.2, 0], ArrowRight: [.2, 0], ArrowUp: [0, -.2], ArrowDown: [0, .2]};
      if (event.key === 'Home') { event.preventDefault(); reset(); }
      else if (event.key === '+' || event.key === '=') { event.preventDefault(); zoomBy(1.2); }
      else if (event.key === '-' || event.key === '_') { event.preventDefault(); zoomBy(1 / 1.2); }
      else if (moves[event.key]) { event.preventDefault(); rotate(...moves[event.key]); }
    });
    $('tool-play').onclick = () => setPlaying(!playing);
    motionPreference.addEventListener('change', event => {
      if (event.matches) setPlaying(false);
    });
    const clock = new THREE.Clock();
    // Avoid advancing through hidden-tab time when the browser suspends frames.
    document.addEventListener('visibilitychange', () => clock.getDelta());
    stage.renderer.setAnimationLoop(() => {
      const elapsed = clock.getDelta();
      if (document.hidden) return;
      if (playing && mixer) mixer.update(elapsed);
      pivot.rotation.set(pitch, yaw, 0, 'YXZ');
      stage.renderer.render(stage.scene, stage.camera);
    });
  } catch (error) {
    console.error(error);
    stage = null;
    showStatus('3D is unavailable. You can still browse the tools.', '3Dがひょうじできませんが、どうぐのなまえはみられます。');
  }
}

// The dice have a game of their own. Their animation waits while it is open.
const diceGame = createDiceGame({
  onOpen: () => setPlaying(false),
  onClose: () => setPlaying(!motionPreference.matches)
});

// Scissors and glue lead to the paper kits.
Pento.set($('box-go'), 'Make a puzzle and boxes with paper →', 'かみで パズルと はこを つくる →');

function showInfo(tool) {
  diceGame.toolChanged(tool.id);
  $('box-invite').hidden = !['scissors', 'glue'].includes(tool.id);
  $('tool-select').value = tool.id;
  Pento.set($('tool-name'), tool.name_en, tool.name_ja);
  for (const [id, button] of buttons) button.setAttribute('aria-pressed', String(id === tool.id));
}

async function select(index) {
  if (!tools.length) return;
  current = (index + tools.length) % tools.length;
  const tool = tools[current];
  const token = ++request;
  history.replaceState(null, '', '#' + tool.id);
  showInfo(tool);
  if (!stage) return;
  releaseAnimation();
  pivot.clear();
  envelope = null;
  reset();
  showStatus('Loading ' + tool.name_en + '…', tool.name_ja + 'をよみこんでいます…');
  try {
    const source = await prop(tool.id);
    if (token !== request) return;
    const clip = source.animations?.find(clip => clip.duration > 0 && clip.tracks.length);
    const instance = displayAsset(source, 3, clip);
    // Each prop's display clone is normalized identically on every selection.
    // Cache its sampled motion envelope so revisiting it is inexpensive.
    if (!envelopes.has(tool.id)) envelopes.set(tool.id, motionEnvelope(instance, clip));
    envelope = envelopes.get(tool.id);
    pivot.add(instance);
    fitView();
    if (clip) {
      animationRoot = instance;
      mixer = new THREE.AnimationMixer(animationRoot);
      action = mixer.clipAction(clip);
      action.setLoop(THREE.LoopRepeat, Infinity);
      action.play();
      // Apply the first authored pose before showing the tool.
      mixer.update(0);
    }
    // Play the original Blender clip unless reduced motion is preferred.
    setPlaying(!motionPreference.matches);
    showStatus('');
  } catch (error) {
    if (token !== request) return;
    console.error(error);
    releaseAnimation();
    pivot.clear();
    envelope = null;
    reset();
    showStatus('Could not load this tool. Select it again to retry.', 'どうぐをよみこめませんでした。もういちどえらんでね。');
  }
}

function makeCabinet() {
  const list = $('tool-options');
  const picker = $('tool-select');
  tools.forEach((tool, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'tool-option';
    button.setAttribute('aria-pressed', 'false');
    button.onclick = () => select(index);
    list.append(button);
    Pento.set(button, tool.name_en, tool.name_ja);
    buttons.set(tool.id, button);
    const option = document.createElement('option');
    option.value = tool.id;
    picker.append(option);
    Pento.set(option, tool.name_en, tool.name_ja);
  });
  $('tool-prev').disabled = $('tool-next').disabled = picker.disabled = false;
  picker.onchange = () => select(tools.findIndex(t => t.id === picker.value));
}

try {
  const registry = await json('props.json');
  if (!Array.isArray(registry) || !registry.length || registry.some(t =>
    !t || typeof t.id !== 'string' || !/^[a-z][a-z0-9_]*$/.test(t.id) ||
    t.model !== `props-models/${t.id}.glb` ||
    typeof t.name_en !== 'string' || !t.name_en.trim() ||
    typeof t.name_ja !== 'string' || !t.name_ja.trim())) {
    throw new Error('Invalid prop registry');
  }
  // Use the same flat registry order for both desktop and mobile controls.
  tools = registry;
  makeCabinet();
  initStage();
  const start = tools.findIndex(t => t.id === (location.hash.slice(1) || 'compass'));
  $('tool-prev').onclick = () => select(current - 1);
  $('tool-next').onclick = () => select(current + 1);
  addEventListener('hashchange', () => {
    const index = tools.findIndex(t => t.id === location.hash.slice(1));
    if (index >= 0 && index !== current) select(index);
  });
  await select(start < 0 ? 0 : start);
} catch (error) {
  console.error(error);
  Pento.set($('tool-list-status'), 'Could not read props.json.', 'props.jsonをよみこめませんでした。');
  showStatus('Could not load the toolbox.', 'どうぐばこをよみこめませんでした。');
}
