import { THREE, $, json, prop, displayAsset, createStage } from './scene.js';

// Labels and descriptions of individual props come only from props.json.
const buttons = new Map();
const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
let tools = [], current = 0, request = 0;
let stage = null, pivot = null, drag = null;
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
  Pento.set(button, playing ? 'Pause animation' : 'Play animation', playing ? 'アニメーションを一時停止' : 'アニメーションを再生');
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
function reset() {
  yaw = .35;
  pitch = -.22;
  if (pivot) pivot.rotation.set(pitch, yaw, 0, 'YXZ');
}
function rotate(dx, dy) {
  yaw += dx;
  pitch = THREE.MathUtils.clamp(pitch + dy, -Math.PI / 2, Math.PI / 2);
  pivot.rotation.set(pitch, yaw, 0, 'YXZ');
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
    Pento.set(canvas, '3D tool. Drag or use arrow keys to orbit.', '3Dの道具。ドラッグまたは矢印キーで視点を変えられます。', 'aria-label');
    canvas.addEventListener('pointerdown', event => {
      if (event.button !== 0 || drag) return;
      drag = {id: event.pointerId, x: event.clientX, y: event.clientY};
      canvas.setPointerCapture(event.pointerId);
    });
    canvas.addEventListener('pointermove', event => {
      if (!drag || event.pointerId !== drag.id) return;
      rotate((event.clientX - drag.x) * .013, (event.clientY - drag.y) * .013);
      drag.x = event.clientX;
      drag.y = event.clientY;
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) {
      canvas.addEventListener(type, event => { if (drag?.id === event.pointerId) drag = null; });
    }
    canvas.addEventListener('keydown', event => {
      const moves = {ArrowLeft: [-.2, 0], ArrowRight: [.2, 0], ArrowUp: [0, -.2], ArrowDown: [0, .2]};
      if (event.key === 'Home') { event.preventDefault(); reset(); }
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
    showStatus('3D is unavailable. You can still explore the tool descriptions.', '3D表示を利用できませんが、道具の説明は読めます。');
  }
}

function showInfo(tool) {
  $('tool-select').value = tool.id;
  Pento.set($('tool-name'), tool.name_en, tool.name_ja);
  Pento.set($('tool-description'), tool.description_en, tool.description_ja);
  const list = $('tool-concepts');
  list.replaceChildren();
  for (const idea of tool.concepts) {
    const li = document.createElement('li');
    list.append(li);
    Pento.set(li, idea.name_en, idea.name_ja);
  }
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
  reset();
  showStatus('Loading ' + tool.name_en + '…', tool.name_ja + 'を読み込んでいます…');
  try {
    const source = await prop(tool.id);
    if (token !== request) return;
    const clip = source.animations?.find(clip => clip.duration > 0 && clip.tracks.length);
    const instance = displayAsset(source, 3, clip);
    pivot.add(instance);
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
    showStatus('Could not load this tool. Select it again to retry.', '道具を読み込めませんでした。もう一度選んでください。');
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
    !t.id || t.model !== `props-models/${t.id}.glb` || !Array.isArray(t.concepts))) {
    throw new Error('Invalid prop registry');
  }
  // Use the same flat registry order for both desktop and mobile controls.
  // Keep category metadata in props.json for future discoveries.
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
  Pento.set($('tool-list-status'), 'Could not read props.json.', 'props.jsonを読み込めませんでした。');
  showStatus('Could not load the toolbox.', '道具箱を読み込めませんでした。');
}
