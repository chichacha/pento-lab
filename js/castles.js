// Pento Castles: guess the pieces, meet the Oz friends, try twelve castles.
// To add a film, paste its YouTube link into data/castles.json.
{
const $ = id => document.getElementById(id);
const IMAGES = 'data/castle-images/';
const two = n => String(n).padStart(2, '0');
const make = (tag, props = {}) => Object.assign(document.createElement(tag), props);

for (const el of document.querySelectorAll('[data-ja]')) Pento.set(el, el.dataset.en, el.dataset.ja);
for (const el of document.querySelectorAll('[data-alt-ja]')) Pento.set(el, el.alt, el.dataset.altJa, 'alt');
Pento.set(document.querySelector('meta[name="description"]'),
  'Twelve clay castles built from pentominoes. Guess the pieces, find the friends from Oz, then try the puzzle yourself.',
  'ペントミノでできた12のねんどのお城。ピースの数を予想して、オズの仲間をさがして、パズルにも挑戦しよう。', 'content');
Pento.set(document.querySelector('title'), 'Pento Castles | Pento Lab', 'ペントのお城 | Pento Lab');
// The puzzle pages open in the language chosen here.
Pento.set($('go'), 'https://shonan-mlab.com/info/?lang=en', 'https://shonan-mlab.com/info/?lang=ja', 'href');
$('sale').hidden = Date.now() >= Date.parse('2027-01-09T00:00:00+09:00');

// Any YouTube link works: youtu.be/ID, /shorts/ID, watch?v=ID, or the ID alone.
const videoID = link => typeof link === 'string'
  ? link.trim().match(/^(?:.*(?:youtu\.be\/|\/shorts\/|\/embed\/|[?&]v=))?([\w-]{11})(?:[?&#/].*)?$/)?.[1] ?? null : null;

function film(castle) {
  const frame = make('iframe', {
    src: 'https://www.youtube-nocookie.com/embed/' + videoID(castle.youtube) + '?rel=0&playsinline=1&autoplay=1',
    allow: 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share',
    allowFullscreen: true, referrerPolicy: 'strict-origin-when-cross-origin'
  });
  Pento.set(frame, `Film of castle ${castle.number}`, `お城${castle.number}の動画`, 'title');
  return frame;
}

function sorted(castle) {
  const img = make('img', { width: 900, height: 1200, src: IMAGES + 'pieces-' + two(castle.number) + '.webp' });
  Pento.set(img, `Every piece of castle ${castle.number}, sorted into rows`, `お城${castle.number}のピースを全部並べたところ`, 'alt');
  return img;
}

function cover(castle, lazy) {
  const img = make('img', { width: 720, height: 1280, alt: castle.cover });
  if (lazy) img.loading = 'lazy';
  img.src = IMAGES + 'cover-' + two(castle.number) + '.webp';
  return img;
}

// The twelve shapes
for (const letter of 'FILNPTUVWXYZ') {
  const cell = make('div');
  cell.append(make('img', { alt: '', src: IMAGES + 'piece-' + letter.toLowerCase() + '.webp' }), letter);
  $('shapes').append(cell);
}

// One real 6 x 10 solution, the one on the Pento Lab homepage
const COLOURS = { F: '#FFADA6', I: '#FDCFAB', L: '#FEE1A7', N: '#D2E3AD', P: '#6BB091', T: '#76E1D7',
  U: '#85D7EF', V: '#A9C7E9', W: '#CBBBE8', X: '#F0B6DF', Y: '#FFAFD0', Z: '#ECD2C1' };
const BOARD = 'NZZPPPLLLLNNZPPXLVVVYNZZXXXWTVYNFUUXWWTVYYFFUWWTTTYFFUUIIIII';
[...BOARD].forEach((letter, i) => {
  const cell = make('i');
  const gap = (step, inside) => inside && BOARD[i + step] === letter ? '0' : '2px';
  cell.style.background = COLOURS[letter];
  cell.style.margin = [gap(-10, i > 9), gap(1, i % 10 < 9), gap(10, i < 50), gap(-1, i % 10 > 0)].join(' ');
  $('board').append(cell);
});
Pento.set($('board'), 'All twelve pentominoes filling a 6 by 10 box', '12種類のペントミノがぴったり入った6×10の箱', 'aria-label');

function guessing() {
  for (const guess of [80, 140, 200]) {
    $('g' + guess).addEventListener('click', () => {
      const playing = videoID(first.youtube);
      const [en, ja] = playing
        ? ['Watch every piece find its place.', 'ピースが全部並ぶところを見てね。']
        : ['Here is every piece, sorted into rows.', 'ピースを全部並べると、こうなります。'];
      if (guess === first.pieces) Pento.set($('verdict'), 'You got it! ' + en, '正解！ ' + ja);
      else Pento.set($('verdict'), `You guessed ${guess}. ` + en, `予想は${guess}個でした。` + ja);
      $('ask').hidden = true;
      $('answer').hidden = false;
      $('frame').classList.add('on');
      $('frame').replaceChildren(playing ? film(first) : sorted(first));
    });
  }
}

let first = null, open = null;
function show(castle) {
  open = castle;
  // Only one film at a time
  if ($('frame').querySelector('iframe')) $('frame').replaceChildren(sorted(first));
  const playing = videoID(castle.youtube);
  Pento.set($('dq'), castle.question.en, castle.question.ja);
  if (playing) Pento.set($('dnote'), 'The answer is hiding in the film.', '答えは動画の中にあります。');
  else Pento.set($('dnote'), 'Look closely at the cover. The film is coming soon.', '表紙をよく見てね。動画は準備中です。');
  const total = [`This castle has ${castle.pieces} pieces in all.`, `ピースは全部で${castle.pieces}個です。`];
  Pento.set($('dans'), castle.answer ? castle.answer.en + ' ' + total[0] : castle.pieces + ' pieces!',
    castle.answer ? castle.answer.ja + total[1] : castle.pieces + '個！');
  $('dans').hidden = true;
  $('dnote').hidden = false;
  $('show').hidden = false;
  $('media').replaceChildren(playing ? film(castle) : cover(castle));
  $('dlg').showModal();
}
$('show').addEventListener('click', () => {
  $('dans').hidden = false;
  $('dnote').hidden = true;
  $('show').hidden = true;
  if (!videoID(open.youtube)) $('media').replaceChildren(sorted(open));
});
$('shut').addEventListener('click', () => $('dlg').close());
$('dlg').addEventListener('click', event => { if (event.target === $('dlg')) $('dlg').close(); });
// Taking the player away also stops the film.
$('dlg').addEventListener('close', () => $('media').replaceChildren());

function card(castle) {
  const button = make('button', { type: 'button' });
  const question = make('span'), note = make('small');
  Pento.set(question, castle.question.en, castle.question.ja);
  if (videoID(castle.youtube)) Pento.set(note, 'Watch the film', '動画を見る');
  else Pento.set(note, 'Film coming soon', '動画は準備中');
  button.append(cover(castle, true), question, note);
  button.addEventListener('click', () => show(castle));
  return button;
}

fetch('data/castles.json')
  .then(response => { if (!response.ok) throw new Error('Could not load castles.json'); return response.json(); })
  .then(({ castles }) => {
    $('grid').replaceChildren(...castles.map(card));
    first = castles[0];
    guessing();
    $('castles-status').hidden = true;
  })
  .catch(error => {
    console.error(error);
    Pento.set($('castles-status'), 'The castles could not be loaded. Please try again later.', 'お城を読み込めませんでした。またあとでためしてね。');
  });
}
