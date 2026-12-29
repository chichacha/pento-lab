// The activities work without WebGL; the host and prop are optional GLB
// illustrations. All four activities use the designs in characters.json.
import { getDiscovery, discoveryToolPath } from './discoveries.js';
import { startU, startW, startF } from './discovery-activities.js';
import { createRouteGuests } from './route-guests.js';
const $ = id => document.getElementById(id);
const route = () => {
  const id = location.hash.slice(1).toUpperCase();
  return getDiscovery(id) ? id : 'X';
};
const characterId = route(), secret = getDiscovery(characterId);
const activities = { U:startU, W:startW, F:startF };
// A change of character starts a fresh little activity, without any
// shared progress or stale animation loop from the previous host.
addEventListener('hashchange', () => {
  if (route() !== characterId) location.reload();
});

function prepareNewDiscovery() {
  document.documentElement.dataset.discovery = characterId;
  if (characterId === 'X') return;
  Pento.set($('discovery-topic'), 'Pento Discovery', 'ペントのちいさなはっけん');
  Pento.set($('discovery-title'), ...secret.title);
  Pento.set($('discovery-intro'), ...secret.intro);
  Pento.set(document.querySelector('title'), ...secret.title.map(t => t + ' | Pento Lab'));
  Pento.set(document.querySelector('meta[name="description"]'), ...secret.intro, 'content');
  const heading = document.createElement('h2');
  heading.id = 'experiment-title';
  Pento.set(heading, ...secret.activity);
  const status = document.createElement('p');
  status.id = 'shape-status';
  status.setAttribute('role', 'status');
  Pento.set(status, 'Getting ready…', 'じゅんびちゅう…');
  $('discovery-experiment').replaceChildren(heading, status);
  $('discovery-note').hidden = true;
  // The host's labels are filled from characters.json after it loads.
  for (const id of ['host-name', 'host-quote', 'host-story']) $(id).textContent = '';
  $('host-character-link').href = 'models.html#' + characterId;
  Pento.set($('host-character-link'), 'Back to the character →', 'キャラクターにもどる →');
  secret.props.forEach((tool, index) => {
    const link = index === 0 ? $('host-tool-link') : document.createElement('a');
    if (index > 0) {
      link.id = 'host-tool-link-' + tool.id;
      $('host-tool-link').parentElement.append(link);
    }
    link.href = discoveryToolPath(characterId, tool.id);
    Pento.set(link, 'Explore the ' + tool.name[0] + ' →', tool.name[1] + 'を みてみよう →');
  });
  $('discovery-toolbox-link').href = discoveryToolPath(characterId);
  Pento.set($('discovery-toolbox-link'), 'Explore the rest of the toolbox →', 'ほかのどうぐも みてみよう →');
  Pento.set($('host-stage'), '3D character and tool', '3Dのキャラクターとどうぐ', 'aria-label');
  Pento.set($('host-status'), 'Loading our little friends…', 'おともだちを よんでいるよ…');
}
prepareNewDiscovery();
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
  const response = await fetch(new URL('../data/characters.json', import.meta.url));
  if (!response.ok) throw new Error('Character data unavailable');
  const list = await response.json();
  const host = list.find(character => character.shape === characterId);
  cells = host?.design?.cells;
  if (!Array.isArray(cells) || cells.length !== 5 ||
      cells.some(cell => !Array.isArray(cell) || cell.length !== 2 || !cell.every(Number.isInteger)) ||
      new Set(cells.map(toKey)).size !== 5) throw new Error('Character design unavailable');
  Pento.set($('host-name'), host.name_en, host.name_ja);
  Pento.set($('host-quote'), host.quote_en, secret.quote_ja ?? host.quote);
  Pento.set($('host-story'), ...(secret.story ?? [host.story_en, host.story]));

  if (characterId !== 'X') {
    Pento.set($('host-character-link'), 'Meet ' + host.name_en + ' →', host.name_ja + 'に あいにいく →');
    document.documentElement.style.setProperty('--discovery-color', host.color);
    const experiment = $('discovery-experiment');
    experiment.replaceChildren();
    if (characterId === 'W') {
      const guests = createRouteGuests(document.querySelector('.discovery-aside'));
      startW(experiment, cells, secret, {characters:list, guests});
    } else activities[characterId](experiment, cells, secret);
    return;
  }
  if (normalize(cells) !== normalize([[1,0],[0,1],[1,1],[2,1],[1,2]])) {
    throw new Error('The experiment requires the five-cell X design.');
  }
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
    model(characterId).then(source => displayAsset(source, 3.8)),
    ...secret.props.map(tool => prop(tool.id).then(source => displayAsset(source, secret.props.length > 1 ? 2.5 : 2.8)))
  ]);
  const group = new THREE.Group();
  const positions = [-1.65, 1.85];
  let left = 0;
  for (let i = 0; i < loaded.length; i++) {
    const item = loaded[i];
    if (item.status !== 'fulfilled') { console.error(item.reason); continue; }
    item.value.rotation.set(-.12, i === 0 ? .24 : -.25, 0);
    if (characterId === 'X') {
      item.value.position.x = positions[i];
    } else {
      // Fit a row of the actual character and one or more tools, regardless
      // of their Blender origins and aspect ratios.
      const bounds = new THREE.Box3().setFromObject(item.value);
      item.value.position.x = left - bounds.min.x;
      item.value.position.y = -(bounds.max.y + bounds.min.y) / 2;
      left += bounds.max.x - bounds.min.x + .45;
    }
    group.add(item.value);
  }
  if (!group.children.length) throw new Error('Host models unavailable');
  stage.scene.add(group);
  if (characterId === 'X') {
    if (group.children.length === 1) group.children[0].position.x = 0;
    stage.fit(7.2, 4.5);
  } else {
    const bounds = new THREE.Box3().setFromObject(group);
    const size = bounds.getSize(new THREE.Vector3());
    group.position.copy(bounds.getCenter(new THREE.Vector3())).negate();
    stage.fit(Math.max(4.5, size.x * 1.16), Math.max(4, size.y * 1.22));
  }
  $('host-status').hidden = group.children.length === loaded.length;
  if (group.children.length !== loaded.length) Pento.set($('host-status'), 'One illustration could not load.', '一部の3Dモデルを読み込めませんでした。');
  stage.renderer.setAnimationLoop(() => {
    if (!document.hidden) stage.renderer.render(stage.scene, stage.camera);
  });
}

startExperiment().catch(error => {
  console.error(error);
  let status = $('shape-status');
  if (!status) {
    status = document.createElement('p');
    status.id = 'shape-status';
    status.setAttribute('role', 'status');
    $('discovery-experiment').replaceChildren(status);
  }
  status.hidden = false;
  Pento.set(status, 'Could not start the activity.', 'あそびを はじめられませんでした。');
});
startHostPreview().catch(error => {
  console.error(error);
  Pento.set($('host-status'), '3D illustrations are unavailable. The experiment still works.', '3Dモデルを表示できませんが、実験は楽しめます。');
});
