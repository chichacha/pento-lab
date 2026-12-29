import * as THREE from 'three';

// Sample the corners of each mesh's oriented bounding box throughout the
// animation. Unlike a single bounding sphere, these points preserve the
// different widths and heights of the actual motion when viewed from an angle.
export function motionEnvelope(root, clip) {
  const meshes = [];
  const points = [];
  const point = new THREE.Vector3();
  root.traverse(node => {
    if (!node.isMesh || !node.geometry?.attributes?.position) return;
    if (!node.geometry.boundingBox) node.geometry.computeBoundingBox();
    const box = node.geometry.boundingBox;
    if (!box || box.isEmpty()) return;
    const corners = [];
    for (const x of [box.min.x, box.max.x])
      for (const y of [box.min.y, box.max.y])
        for (const z of [box.min.z, box.max.z])
          corners.push(new THREE.Vector3(x, y, z));
    meshes.push({node, corners});
  });

  function capture() {
    root.updateMatrixWorld(true);
    for (const {node, corners} of meshes) {
      for (const corner of corners) {
        point.copy(corner).applyMatrix4(node.matrixWorld);
        points.push(point.x, point.y, point.z);
      }
    }
  }

  // Include the original pose and sample both the clip's keyframes and the
  // intermediate motion. Only the display clone is ever posed or changed.
  capture();
  if (clip && Number.isFinite(clip.duration) && clip.duration > 0) {
    const mixer = new THREE.AnimationMixer(root);
    const action = mixer.clipAction(clip);
    action.setLoop(THREE.LoopOnce, 1);
    action.clampWhenFinished = true;
    action.play();
    const samples = Math.min(240, Math.max(24, Math.ceil(clip.duration * 24)));
    const times = new Set(Array.from({length: samples + 1}, (_, i) => clip.duration * i / samples));
    for (const track of clip.tracks) {
      for (const time of track.times) if (time >= 0 && time <= clip.duration) times.add(time);
    }
    try {
      for (const time of [...times].sort((a, b) => a - b)) {
        mixer.setTime(time);
        capture();
      }
    } finally {
      mixer.stopAllAction();
      mixer.uncacheRoot(root);
      root.updateMatrixWorld(true);
    }
  }
  if (!points.length || points.some(value => !Number.isFinite(value))) {
    throw new Error('Invalid tool motion envelope');
  }
  return Float32Array.from(points);
}

// The viewer's camera faces the XY plane. Rotate every motion-envelope point
// into the current viewing angle, then fit its projected rectangle.
export function projectedEnvelope(points, rotation) {
  const m = new THREE.Matrix4().makeRotationFromEuler(rotation).elements;
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (let i = 0; i < points.length; i += 3) {
    const x = points[i], y = points[i + 1], z = points[i + 2];
    const px = m[0] * x + m[4] * y + m[8] * z;
    const py = m[1] * x + m[5] * y + m[9] * z;
    minX = Math.min(minX, px);
    maxX = Math.max(maxX, px);
    minY = Math.min(minY, py);
    maxY = Math.max(maxY, py);
  }
  return {
    width: Math.max(.1, maxX - minX),
    height: Math.max(.1, maxY - minY),
    centerX: (minX + maxX) / 2,
    centerY: (minY + maxY) / 2
  };
}
