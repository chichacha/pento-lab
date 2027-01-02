// A clean, portable GLB of placed pieces only: no floor grid, ghost, lights or camera.
// Three.js's custom onBeforeCompile plaster noise cannot be encoded in glTF;
// exported PBR materials keep their base colours and ordinary texture maps.
export async function exportPlacedGLB(exporter, composition) {
  if (!composition.children.length) throw new Error('Nothing to export');
  // Export a clone so fixes for unsupported shader hooks never affect the live scene.
  const root = composition.clone(true);
  root.traverse(object => {
    if (!object.isMesh) return;
    // GLTFExporter only exports the standard material parameters, not shader patches.
    // Isolate material instances, leaving the rendered studio untouched.
    if (Array.isArray(object.material)) object.material = object.material.map(m => m.clone());
    else if (object.material) object.material = object.material.clone();
  });
  const buffer = await exporter.parseAsync(root, {
    binary: true, onlyVisible: true, trs: true, maxTextureSize: 2048
  });
  if (!(buffer instanceof ArrayBuffer)) throw new Error('GLB encoder returned invalid data');
  return new Blob([buffer], {type:'model/gltf-binary'});
}
