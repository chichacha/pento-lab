// The symmetry experiment works without WebGL. The GLBs are optional
// illustrations; the mathematical shape comes from characters.json.
const $ = id => document.getElementById(id);
let cells = [], turns = 0;
const controls = ['turn-left', 'turn-right', 'turn-reset', 'show-marker'];
const positions = {
  '1,0': ['top', '上'],
  '2,1': ['right', '右'],
  '1,2': ['bottom', '下'],
  '0,1': ['left', '左']
};
const modulo = (n, m) => ((n % m) + m) % m;
const toKey = cell => cell.join(',');
const normalize = shape => shape.map(toKey).sort().join(';');

function rotated(cell, quarterTurns) {
  let [x, y] = cell;
  for (let i = 0; i < modulo(quarterTurns, 4); i++) [x, y] = [2 - y, x];
  return [x, y];
}

function tile(layer, x, y, className) {
  const el = document.createElement('span');
  el.className = className;
  el.style.gridColumn = String(x + 1);
  el.style.gridRow = String(y + 1);
  layer.append(el);
  return el;
}

function update(reset = false) {
  const layer = $('turn-layer');
  // On reset, don't unwind several complete revolutions.
  if (reset) layer.classList.add('instant');
  layer.style.transform = `rotate(${turns * 90}deg)`;
  if (reset) {
    void layer.offsetWidth;
    layer.classList.remove('instant');
  }
  const angle = modulo(turns, 4) * 90;
  $('angle').textContent = angle + '°';
  const same = normalize(cells) === normalize(cells.map(c => rotated(c, turns)));
  if (turns === 0) {
    Pento.set($('turn-result'), 'Turn the shape and compare the outline.', '図形を回して、元の輪郭と比べてみよう。');
  } else if (same) {
    Pento.set($('turn-result'), `Same outline at ${angle}°! The X still fits exactly.`, `${angle}°：同じ輪郭！ Xは元の形にぴったり重なります。`);
  } else {
    Pento.set($('turn-result'), 'The outline is different.', '輪郭が変わりました。');
  }
  const marker = $('show-marker').checked;
  $('shape-board').classList.toggle('hide-marker', !marker);
  const location = positions[toKey(rotated([1, 0], turns))];
  Pento.set($('marker-result'),
    !turns || !marker ? '' : `The marked square is at the ${location[0]}. Angle: ${angle}°.`,
    !turns || !marker ? '' : `印をつけたマスは${location[1]}にあります。角度：${angle}°。`);
}

async function startExperiment() {
  const response = await fetch(new URL('./data/characters.json', import.meta.url));
  if (!response.ok) throw new Error('Character data unavailable');
  const list = await response.json();
  const host = list.find(character => character.shape === 'X');
  if (!host || !Array.isArray(host.design?.cells)) throw new Error('X design unavailable');
  cells = host.design.cells;
  if (normalize(cells) !== normalize([[1,0],[0,1],[1,1],[2,1],[1,2]])) {
    throw new Error('The experiment requires the five-cell X design.');
  }
  Pento.set($('host-name'), host.name_en, host.name_ja);
  Pento.set($('host-quote'), host.quote_en, host.quote);
  Pento.set($('host-story'), host.story_en, host.story);
  for (let y = 0; y < 3; y++) for (let x = 0; x < 3; x++) tile($('grid'), x, y, 'grid-square');
  for (const [x, y] of cells) {
    tile($('outline'), x, y, 'outline-square');
    const el = tile($('turn-layer'), x, y, 'pento-square');
    if (x === 1 && y === 0) el.classList.add('tracked-square');
  }
  $('turn-left').onclick = () => { turns--; update(); };
  $('turn-right').onclick = () => { turns++; update(); };
  $('turn-reset').onclick = () => { turns = 0; update(true); };
  $('show-marker').onchange = () => update();
  for (const id of controls) $(id).disabled = false;
  $('shape-status').hidden = true;
  update();
}

async function startHostPreview() {
  const { THREE, model, prop, displayAsset, createStage } = await import('./scene.js');
  const stage = createStage($('host-stage'));
  const loaded = await Promise.allSettled([
    model('X').then(source => displayAsset(source, 3.8)),
    prop('compass').then(source => displayAsset(source, 2.8))
  ]);
  const group = new THREE.Group();
  const positions = [-1.65, 1.85];
  for (let i = 0; i < loaded.length; i++) {
    const item = loaded[i];
    if (item.status === 'fulfilled') {
      item.value.position.x = positions[i];
      item.value.rotation.set(-.12, i === 0 ? .24 : -.25, 0);
      group.add(item.value);
    } else console.error(item.reason);
  }
  if (!group.children.length) throw new Error('Host models unavailable');
  if (group.children.length === 1) group.children[0].position.x = 0;
  stage.scene.add(group);
  stage.fit(7.2, 4.5);
  $('host-status').hidden = group.children.length === 2;
  if (group.children.length !== 2) Pento.set($('host-status'), 'One illustration could not load.', '一部の3Dモデルを読み込めませんでした。');
  stage.renderer.setAnimationLoop(() => {
    if (!document.hidden) stage.renderer.render(stage.scene, stage.camera);
  });
}

startExperiment().catch(error => {
  console.error(error);
  Pento.set($('shape-status'), 'Could not load the X shape.', 'Xの形を読み込めませんでした。');
});
startHostPreview().catch(error => {
  console.error(error);
  Pento.set($('host-status'), '3D illustrations are unavailable. The experiment still works.', '3Dモデルを表示できませんが、実験は楽しめます。');
});
