import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export { THREE };
export const IDS = [...'FILNPTUVWXYZ'];
export const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const $ = id => document.getElementById(id);
const data = new URL('../data/', import.meta.url);  // switching to use self-contained assets.

export async function json(path) {
  const response = await fetch(new URL(path, data));
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.json();
}

// These are the existing Blender exports, not new approximations of the characters.
const loader = new GLTFLoader();
// Cache by the full relative path so identical IDs in different collections
// never collide. Failed loads are evicted and can be retried.
const assets = new Map();
function loadAsset(path) {
  if (!assets.has(path)) {
    assets.set(path, loader.loadAsync(new URL(path, data).href)
      .then(gltf => {
        // GLTFLoader returns animation clips separately from the scene graph.
        // Retain them without changing the existing scene-returning API.
        gltf.scene.animations = gltf.animations;
        return gltf.scene;
      })
      .catch(error => { assets.delete(path); throw error; }));
  }
  return assets.get(path);
}

export function model(name) {
  return loadAsset(`models/${name}.glb`);
}

// Props have their own namespace and are only loaded when requested.
export function prop(id) {
  if (typeof id !== 'string' || !/^[a-z][a-z0-9_]*$/.test(id)) {
    return Promise.reject(new Error('Invalid prop ID: ' + id));
  }
  return loadAsset(`props-models/${id}.glb`);
}

// Centre and scale a clone for display. Never modify the cached source,
// or assume the Blender exports share an origin or scale.
export function displayAsset(source, diameter = 3, clip = null) {
  const asset = source.clone(true);
  asset.updateMatrixWorld(true);
  const bounds = new THREE.Box3().setFromObject(asset);
  if (clip && Number.isFinite(clip.duration) && clip.duration > 0) {
    // Props can move well beyond their rest-pose bounds. Sample the authored
    // animation on the private clone so the entire motion fits the stage.
    const mixer = new THREE.AnimationMixer(asset);
    const action = mixer.clipAction(clip);
    action.setLoop(THREE.LoopOnce, 1);
    action.clampWhenFinished = true;
    action.play();
    const samples = Math.min(240, Math.max(24, Math.ceil(clip.duration * 24)));
    const frame = new THREE.Box3();
    for (let i = 0; i <= samples; i++) {
      mixer.setTime(clip.duration * i / samples);
      bounds.union(frame.setFromObject(asset));
    }
    mixer.stopAllAction();
    mixer.uncacheRoot(asset);
    asset.updateMatrixWorld(true);
  }
  const sphere = bounds.getBoundingSphere(new THREE.Sphere());
  if (bounds.isEmpty() || !Number.isFinite(sphere.radius) || sphere.radius <= 0) {
    throw new Error('Empty display asset');
  }
  const offset = new THREE.Group();
  offset.position.copy(sphere.center).negate();
  offset.add(asset);
  const normalized = new THREE.Group();
  normalized.add(offset);
  normalized.scale.setScalar(diameter / (2 * sphere.radius));
  return normalized;
}

export function createStage(container) {
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, .1, 100);
  camera.position.set(0, 0, 25);
  camera.lookAt(0, 0, 0);
  const renderer = new THREE.WebGLRenderer({ antialias:true, alpha:true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  container.append(renderer.domElement);

  scene.add(new THREE.HemisphereLight(0xfffcf5, 0xa79ab8, 2.0));
  const key = new THREE.DirectionalLight(0xfff3df, 2.2);
  key.position.set(-4, 7, 8);
  const fill = new THREE.DirectionalLight(0xe1eaff, .85);
  fill.position.set(5, 3, -4);
  scene.add(key, fill);

  // Width/height are world-space dimensions including any desired margin.
  let framing = [12, 8];
  let canvasWidth = 0, canvasHeight = 0;
  function resize() {
    const w = container.clientWidth, h = container.clientHeight;
    if (!w || !h) return;
    if (w !== canvasWidth || h !== canvasHeight) {
      renderer.setSize(w, h, false);
      canvasWidth = w;
      canvasHeight = h;
    }
    const aspect = w / h;
    const halfH = Math.max(framing[1] / 2, framing[0] / (2 * aspect));
    camera.top = halfH;
    camera.bottom = -halfH;
    camera.left = -halfH * aspect;
    camera.right = halfH * aspect;
    camera.updateProjectionMatrix();
  }
  function fit(width, height) { framing = [width, height]; resize(); }
  const observer = new ResizeObserver(resize);
  observer.observe(container);
  resize();
  return { scene, renderer, camera, fit };
}

// Backing tray is a separate display element; original GLB geometry/materials are unchanged.
export function makeTray(width, height) {
  const tray = new THREE.Mesh(
    new RoundedBoxGeometry(width + .32, height + .32, .32, 4, .13),
    new THREE.MeshStandardMaterial({ color:0xd7c9bd, roughness:.9 })
  );
  tray.position.z = -.72;
  return tray;
}
