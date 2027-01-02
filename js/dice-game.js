// "The secret of the dice" — a little game for the dice in the Toolbox.
// Mike, the white die, is the host, with a rose for a microphone. Go-chan, the
// pink die, turns around (“go” is five in Japanese). Children find out for
// themselves that opposite sides make 7, and then who sits where 5 should be.
// The pictures ask the questions: a “?” hides behind the die, answers are dice
// faces to tap, and the sum is dots to count. Keep the words to one short line.
import { THREE, $, prop, displayAsset, createStage } from './scene.js';

// All the words, in [English, Japanese]. Change them here.
// \u00a0 is a space that keeps a sum like 3 + 4 together on one line.
const words = {
  name: ['The secret of the dice', 'サイコロの ひみつ'],
  play: ['Find the secret of the dice →', 'サイコロの ひみつを さがす →'],
  close: ['← Back to the dice', '← サイコロに もどる'],
  next: ['Next →', 'つぎへ →'],
  again: ['Play again', 'もういちど あそぶ'],
  mike: ['Mike', 'マイクさん'],
  go: ['Go-chan', 'ゴーちゃん'],
  ask: n => [`Who's hiding behind ${n}?`, `${n}の うしろは、だあれ？`],
  yes: n => [`It's ${n}!`, `${n}が いた！`],
  rule: ['Can you see the secret?', 'サイコロの ひみつ、わかるかな？'],
  ruleYes: ['They both make 7!', 'どちらも 7！'],
  last: ['So who is behind 2?', 'じゃあ、2の うしろは？'],
  reveal: ['And hiding behind 2 is…', '2の うしろに いたのは…'],
  end: ["Surprise! I'm Go-chan, and I'm the 5!", 'じゃーん！　5は、\u2060わたし。 ゴーちゃんだよ！'],
  more: ['Find a dice at home. Does its secret make 7 too?', 'おうちの サイコロも しらべてみよう。うらと おもてで 7に なるかな？'],
  // Only for screen readers: everyone else sees these.
  no: n => [`${n}: not that one. Have another guess!`, `${n}は ちがうみたい。もういちど！`],
  sums: ['3 plus 4 makes what? 6 plus 1 makes what?', '3 たす 4は？　6 たす 1は？'],
  sumsDone: ['3 plus 4 makes 7. 6 plus 1 makes 7.', '3 たす 4は 7。6 たす 1は 7。'],
  showing: n => [`The pink die shows ${n}.`, `ピンクの サイコロは ${n}。`],
  smile: ['The pink die shows a smiling face, with 2 hiding behind it.', 'ピンクの サイコロは にっこりがお。うしろは 2。']
};
// A flat picture of one side of a die. Dots sit on a 3 × 3 grid.
const dots = { 1: [4], 2: [2, 6], 3: [0, 4, 8], 4: [0, 2, 6, 8], 5: [0, 2, 4, 6, 8], 6: [0, 2, 3, 5, 6, 8] };
function face(n, countFrom) {
  const spots = n === 'smile'
    ? '<circle cx="35" cy="42" r="7"/><circle cx="65" cy="42" r="7"/><path d="M34 62q16 17 32 0" fill="none" stroke="#22356f" stroke-width="6" stroke-linecap="round"/>'
    : n === '?' ? '<text x="50" y="72" text-anchor="middle" font-size="62" font-weight="900">?</text>'
    : dots[n].map((spot, i) => {
      const x = 24 + 26 * (spot % 3), y = 24 + 26 * Math.floor(spot / 3);
      const dot = `<circle cx="${x}" cy="${y}" r="${n === 1 ? 15 : 11}"${n === 1 ? ' fill="#e5484d"' : ''}/>`;
      return countFrom === undefined ? dot : dot + `<text class="dice-count" style="--i:${countFrom + i}" x="${x}" y="${y + 6}" text-anchor="middle" font-size="17" font-weight="900" fill="#fff">${countFrom + i + 1}</text>`;
    }).join('');
  return `<svg class="dice-face${n === '?' ? ' is-hiding' : n === 'smile' ? ' is-smile' : ''}" viewBox="0 0 100 100" aria-hidden="true" fill="#22356f"><rect x="4" y="4" width="92" height="92" rx="20"/>${spots}</svg>`;
}
// The game itself: which side is in front, and who is behind it.
const steps = [
  { front: 3, answer: 4 },
  { front: 6, answer: 1 },
  { rule: true, answer: 7, choices: [5, 6, 7, 8] },
  { front: 2, answer: 5, last: true }
];

// Turns that bring each side to the front. The pink face stays out of sight
// (underneath or behind) until the end, so it can be a surprise.
const turn = (x, y, z) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'XYZ'));
const sides = {
  3: turn(0, 0, -Math.PI / 2).multiply(turn(0, Math.PI / 2, 0)),
  6: turn(0, 0, Math.PI).multiply(turn(-Math.PI / 2, 0, 0)),
  2: turn(0, Math.PI, 0)
};
// Where the host stands: [x, y, z, lean forward, face the pink die, tip over].
const host = {
  child: [-2.75, -.65, 0, .26, .22, 0],    // asking the child
  pink: [-2.6, -.65, 0, .2, .62, -.06],    // watching the pink die turn
  interview: [-1.6, -.8, 2, .1, .5, .2]   // holding out the rose microphone
};
// The “?” that peeks out from behind the pink die.
function questionMark() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 256;
  const c = canvas.getContext('2d');
  c.fillStyle = '#ffd23f'; c.strokeStyle = '#22356f'; c.lineWidth = 12;
  c.beginPath(); c.arc(128, 128, 116, 0, Math.PI * 2); c.fill(); c.stroke();
  c.fillStyle = '#22356f'; c.font = '900 170px "Zen Maru Gothic",sans-serif';
  c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText('?', 128, 136);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  const mark = new THREE.Sprite(new THREE.SpriteMaterial({ map, toneMapped: false }));
  mark.scale.setScalar(1.7);
  return mark;
}
const calm = matchMedia('(prefers-reduced-motion: reduce)');

export function createDiceGame({ onOpen, onClose }) {
  const game = $('dice-game'), invite = $('dice-invite'), keys = $('dice-keys');
  const say = (id, text, attr) => Pento.set($(id), ...text, attr);
  let stage = null, pink = null, white = null, mark = null, flat = false;
  let step = 0, solved = false, pairs = [];
  let from = 0, to = 0, movedAt = -1e9, shownAt = -1e9, partyAt = Infinity;
  let place = host.child, stand = [...host.child], last = 0, timer = 0, peek = 0;

  function pose(now) {
    if (!pink || !white) return;
    // While a question is open, the die sways as if to say “look behind me”.
    const sway = solved || calm.matches ? 0 : Math.sin((now - shownAt) / 750) * .32;
    peek += (sway - peek) * (1 - Math.exp(-Math.min(100, now - last) / 120));
    mark.visible = !solved;
    mark.position.set(3.15, 1.35 + (calm.matches ? 0 : Math.sin(now / 420) * .12), -4);
    const t = calm.matches ? 1 : Math.min(1, (now - movedAt) / 950), ease = t * t * (3 - 2 * t);
    const arrive = calm.matches ? 1 : Math.min(1, (now - shownAt) / 350);
    const beat = (now - partyAt) / 380;
    const jump = !calm.matches && beat > 0 && beat < 4 ? Math.abs(Math.sin(Math.PI * beat)) * .5 * (1 - beat / 5) : 0;
    pink.position.set(1.25, -.1 + Math.sin(Math.PI * t) * .55 + jump, 0);
    pink.scale.setScalar(.85 + .15 * arrive);
    pink.quaternion.copy(turn(.3, 0, 0)).multiply(turn(0, -.3 + peek + from + (to - from) * ease, 0))
      .multiply(sides[steps[step].front ?? 6]);
    const amount = calm.matches ? 1 : 1 - Math.exp(-Math.min(100, now - last) / 130);
    last = now;
    stand = stand.map((value, i) => value + (place[i] - value) * amount);
    const [x, y, z, lean, face, tip] = stand;
    white.position.set(x, y, z);
    white.rotation.set(lean, face, tip + (calm.matches ? 0 : Math.sin(now / 900) * .04));
  }
  async function load() {
    if (stage) return;
    try {
      stage = createStage($('dice-stage'));
      stage.fit(9, 5.1);
      let pair = await prop('dice');
      while (pair.children.length === 1) pair = pair.children[0];
      const [a, b] = pair.children.map((die, i) => {
        const forward = die.clone();
        forward.quaternion.identity(); // The smile looks straight ahead.
        const group = new THREE.Group();
        group.add(displayAsset(forward, i ? 5 : 3.3));
        stage.scene.add(group);
        return group;
      });
      mark = questionMark();
      stage.scene.add(mark);
      white = a;
      pink = b;
    } catch (error) {
      // Every question names its number, so the game still works without 3D.
      console.error(error);
      flat = true;
      $('dice-stage').hidden = true;
    }
  }

  function button(text, action, className = '') {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = className;
    if (text) Pento.set(b, ...text);
    b.onclick = action;
    return b;
  }
  // The pairs found so far, and the one being looked for.
  const sum = (a, b, total, mood = '') => `<li class="${mood}">${face(a)}${total ? '<i>+</i>' : ''}${face(b)}${total ? `<b>= ${total}</b>` : ''}</li>`;
  function drawPairs(tried) {
    const now = steps[step], list = $('dice-pairs'), secret = step > 2 ? 7 : 0;
    list.hidden = !!now.rule;
    list.innerHTML = pairs.map(([a, b]) => sum(a, now.last && a === 2 && !$('dice-more').hidden ? 'smile' : b, secret)).join('')
      + (solved || now.rule ? '' : tried ? sum(now.front, tried, secret && now.front + tried, 'is-wrong') : sum(now.front, '?', secret, 'is-asking'));
  }
  // The secret: dots to add up. After a wrong guess they are counted, 1 to 7.
  function drawSums(count) {
    const total = solved ? '<b class="dice-total is-found">7</b>' : '<b class="dice-total">?</b>';
    $('dice-sums').innerHTML = pairs.slice(0, 2).map(([a, b]) =>
      `<p>${face(a, count ? 0 : undefined)}<i>+</i>${face(b, count ? a : undefined)}<i>=</i>${total}</p>`).join('');
    say('dice-sums', solved ? words.sumsDone : words.sums, 'aria-label');
  }
  function draw() {
    const now = steps[step];
    $('dice-stage').hidden = flat || !!now.rule;
    $('dice-sums').hidden = !now.rule;
    if (now.rule) drawSums();
    if (now.front) say('dice-stage', solved ? (now.last ? words.smile : words.showing(now.answer)) : words.showing(now.front), 'aria-label');
    $('dice-more').hidden = !(now.last && solved);
    drawPairs();
    // Go-chan has the last word.
    const go = !!(now.last && solved);
    $('dice-say').classList.toggle('from-pink', go);
    say('dice-speaker', go ? words.go : words.mike);
    if (solved) {
      const b = now.last ? button(words.again, start, 'dice-go') : button(words.next, () => show(step + 1), 'dice-go');
      keys.replaceChildren(b);
      b.focus({ preventScroll: true });
    } else {
      keys.replaceChildren(...(now.choices || [1, 2, 3, 4, 5, 6].filter(n => n !== now.front)).map(n => {
        const b = button(now.rule ? [n, n] : null, event => guess(n, event.currentTarget), now.rule ? 'dice-number' : 'dice-number is-face');
        if (!now.rule) { b.innerHTML = face(n); b.setAttribute('aria-label', n); }
        return b;
      }));
    }
  }
  function show(index) {
    step = index;
    clearTimeout(timer);
    solved = false;
    partyAt = Infinity;
    place = host.child;
    from = to = 0;
    shownAt = performance.now();
    const now = steps[step];
    $('dice-hint').textContent = '';
    say('dice-say', now.rule ? words.rule : now.last ? words.last : words.ask(now.front));
    draw();
    keys.focus({ preventScroll: true });
  }
  function guess(n, key) {
    const now = steps[step];
    if (n !== now.answer) {
      key.classList.add('is-tried');
      say('dice-hint', words.no(n));
      // Show what went wrong: count the dots, or try the guess in the pair.
      if (now.rule) drawSums(true);
      else {
        clearTimeout(timer);
        drawPairs(n);
        timer = setTimeout(drawPairs, 1500);
      }
      return;
    }
    clearTimeout(timer);
    solved = true;
    $('dice-hint').textContent = '';
    if (!now.rule) {
      pairs.push([now.front, now.answer]);
      to = Math.PI;
      movedAt = performance.now();
      place = host.pink;
    }
    if (now.last) {
      // The host builds up to it, then holds out the microphone.
      say('dice-say', words.reveal);
      keys.replaceChildren();
      drawPairs();
      timer = setTimeout(() => {
        place = host.interview;
        partyAt = performance.now() + 250;
        say('dice-say', words.end);
        draw();
      }, 1700);
      return;
    }
    say('dice-say', now.rule ? words.ruleYes : words.yes(n));
    draw();
  }
  function start() { pairs = []; show(0); }

  function open() {
    onOpen();
    game.hidden = false;
    invite.hidden = true;
    game.parentElement.classList.add('is-playing');
    void load();
    stage?.renderer.setAnimationLoop(() => {
      if (document.hidden) return;
      pose(performance.now());
      stage.renderer.render(stage.scene, stage.camera);
    });
    start();
    // On a phone, the answers would start below the screen.
    if (keys.getBoundingClientRect().bottom > innerHeight) {
      game.scrollIntoView({ block: 'start', behavior: calm.matches ? 'auto' : 'smooth' });
    }
  }
  function close() {
    if (game.hidden) return;
    clearTimeout(timer);
    stage?.renderer.setAnimationLoop(null);
    game.hidden = true;
    game.parentElement.classList.remove('is-playing');
  }

  say('dice-game', words.name, 'aria-label');
  say('dice-more', words.more);
  say('dice-play', words.play);
  say('dice-close', words.close);
  $('dice-play').onclick = open;
  $('dice-close').onclick = () => { close(); invite.hidden = false; onClose(); $('dice-play').focus(); };
  // The Toolbox calls this whenever another tool is chosen.
  return { toolChanged(id) { close(); invite.hidden = id !== 'dice'; } };
}
