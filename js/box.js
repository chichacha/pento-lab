// A pentomino puzzle and paper boxes to print. The words work without 3D; scissors and glue are a bonus.
const $ = id => document.getElementById(id);

for (const el of document.querySelectorAll('[data-ja]')) Pento.set(el, el.textContent, el.dataset.ja);
Pento.set($('box-poster'), 'Little Reach pops out of a box, next to Mike the die', 'はこから とびだす のびのびちゃんと、サイコロの マイク', 'alt');
Pento.set($('box-stage'), 'Scissors and glue', 'はさみと のり', 'aria-label');

// The PDFs are not on the live site yet: the server has to accept them first. Then set this to true
// and take ':!*.pdf' out of .github/workflows/deploy.yml. Until then each page can be printed on its own.
const pdfsReady = false;
if (!pdfsReady) {
  document.querySelector('.box-paper').remove();
  for (const buttons of document.querySelectorAll('.box-downloads')) {
    const soon = document.createElement('p');
    Pento.set(soon, 'The PDF is coming soon. For now, you can print one page at a time, further down.',
      'PDFは もうすぐ！ いまは、したの ほうから 1ページずつ いんさつできるよ。');
    buttons.replaceWith(soon);
  }
}

// A4 almost everywhere, US Letter in North America.
function choosePaper(paper) {
  for (const link of document.querySelectorAll('[data-kit]')) {
    link.href = `data/box-kit/${link.dataset.kit}-${paper}${link.dataset.kind || ''}.pdf`;
  }
}
const papers = document.querySelectorAll('input[name="paper"]');
for (const input of papers) {
  if (input.value === 'letter' && /-(US|CA)$/i.test(navigator.language)) input.checked = true;
  if (input.checked) choosePaper(input.value);
  input.addEventListener('change', () => choosePaper(input.value));
}

const friends = [
  ['X', 'Uncle Center', 'まんなかおじさん'], ['T', 'Auntie Tidy', 'しきりやおばさん'],
  ['L', 'Little Reach', 'のびのびちゃん'], ['W', 'Auntie Step', 'こつこつおばさん'],
  ['Z', 'Auntie Link', 'つなぎおばさん'], ['N', 'Nudge', 'ずらしくん'],
  ['F', 'Little Fidget', 'くねくねちゃん'], ['Y', 'Little Detour', 'はみだしくん']
];
const puzzlePages = [
  ['pieces-1', 'Friends, page 1', 'なかまたち ①'], ['pieces-2', 'Friends, page 2', 'なかまたち ②'],
  ['starter', 'Starter board', 'はじめての ボード'], ['board', '6 × 10 board', '6 × 10の ボード']
];
function showPage(list, file, en, ja) {
  const item = document.createElement('li');
  const link = document.createElement('a');
  const image = document.createElement('img');
  const name = document.createElement('span');
  link.href = image.src = `data/box-kit/${file}.svg`;
  link.target = '_blank';
  image.width = 190;
  image.height = 256;
  image.loading = 'lazy';
  image.alt = '';
  Pento.set(name, en, ja);
  link.append(image, name);
  item.append(link);
  list.append(item);
}
for (const [page, en, ja] of puzzlePages) showPage($('puzzle-pages'), `puzzle-${page}`, en, ja);
for (const [letter, en, ja] of friends) showPage($('box-friends'), `box-${letter}`, en, ja);

// A picture says "coming soon" until data/box-film.json has the YouTube ID.
async function showFilm() {
  const response = await fetch('data/box-film.json');
  const id = response.ok ? (await response.json()).youtubeId : '';
  if (!/^[A-Za-z0-9_-]{11}$/.test(id)) return;
  const frame = document.createElement('iframe');
  frame.src = `https://www.youtube-nocookie.com/embed/${id}?playsinline=1&rel=0`;
  frame.allow = 'encrypted-media; picture-in-picture; web-share; fullscreen';
  frame.allowFullscreen = true;
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  Pento.set(frame, 'Who will this box become?', 'この はこ、ひらくと だあれ？', 'title');
  $('box-player').replaceChildren(frame);
}

async function showTools() {
  const { THREE, prop, displayAsset, createStage, reduced } = await import('./scene.js');
  const sources = await Promise.all(['scissors', 'glue'].map(prop));
  const stage = createStage($('box-stage'));
  stage.fit(6.6, 3.5);
  const mixers = sources.map((source, i) => {
    const clip = source.animations?.find(c => c.duration > 0 && c.tracks.length);
    const tool = displayAsset(source, 3, clip);
    const place = new THREE.Group();
    place.position.x = i ? 1.6 : -1.6;
    place.rotation.set(.2, i ? -.3 : .3, 0);
    place.add(tool);
    stage.scene.add(place);
    if (!clip) return null;
    const mixer = new THREE.AnimationMixer(tool);
    mixer.clipAction(clip).play();
    mixer.update(0);
    return mixer;
  }).filter(Boolean);
  const clock = new THREE.Clock();
  stage.renderer.setAnimationLoop(() => {
    const elapsed = Math.min(clock.getDelta(), .1);
    if (!reduced) for (const mixer of mixers) mixer.update(elapsed);
    stage.renderer.render(stage.scene, stage.camera);
  });
}

showFilm().catch(error => console.warn('The film is not available:', error));
showTools().catch(error => { console.warn('3D is not available:', error); $('box-stage').hidden = true; });
