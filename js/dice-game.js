// "Who's hiding behind?" — a little game for the dice in the Toolbox.
// Mike, the white die, is the host, with a rose for a microphone. Go-chan, the
// pink die, turns around (“go” is five in Japanese). Children find out for
// themselves that opposite sides make 7, and then who sits where 5 should be.
import { THREE, $, prop, displayAsset, createStage } from './scene.js';

// All the words, in [English, Japanese]. Change them here.
// \u00a0 is a space that keeps a sum like 3 + 4 together on one line.
const words = {
  title: ["Who's hiding behind?", 'うしろに いるのは、だあれ？'],
  play: ["Play “Who's hiding behind?”", '「うしろに いるのは、だあれ？」で あそぶ'],
  close: ['← Back to the dice', '← サイコロに もどる'],
  next: ['Next →', 'つぎへ →'],
  again: ['Play again', 'もういちど あそぶ'],
  mike: ['Mike', 'マイクさん'],
  go: ['Go-chan', 'ゴーちゃん'],
  hello: n => [`I'm Mike, your host! Who's hiding behind ${n}?`, `しかいの マイクです！　${n}の うしろに いるのは、だあれ？`],
  ask: n => [`Who's hiding behind ${n}?`, `${n}の うしろに いるのは、だあれ？`],
  no: ['Not that one. Have another guess!', 'ちがうみたい。もういちど！'],
  yes: n => [`You found ${n}!`, `${n}が みつかった！`],
  rule: ['Look at our two pairs. What does each pair add up to?', 'ふたつの ペアを みてね。たすと、いくつに なるかな？'],
  ruleNo: ['Hmm. Try 3\u00a0+\u00a04, then 6\u00a0+\u00a01.', 'うーん。3\u00a0+\u00a04\u00a0と 6\u00a0+\u00a01\u00a0を たしてみよう。'],
  ruleYes: ['Seven! Both pairs make 7. That is our secret.', '7！　どちらも たすと\u00a07。これが ひみつだよ。'],
  last: ["Now you know our secret. Who's hiding behind 2?", 'ひみつが わかったね。じゃあ、2の うしろは だあれ？'],
  lastNo: ['2 and what make 7?', '2と いくつで 7に なるかな？'],
  reveal: ['And hiding behind 2 is…', '2の うしろに いたのは…'],
  end: ["Surprise! I'm Go-chan, and I'm the 5!", 'じゃーん！　5は、わたし。 ゴーちゃんだよ！'],
  more: ['Find a dice at home. Does its secret make 7 too?', 'おうちの サイコロも しらべてみよう。うらと おもてで 7に なるかな？'],
  showing: n => [`The pink die shows ${n}.`, `ピンクの サイコロは ${n}。`],
  smile: ['The pink die shows a smiling face, with 2 hiding behind it.', 'ピンクの サイコロは にっこりがお。うしろは 2。']
};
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
const calm = matchMedia('(prefers-reduced-motion: reduce)');

export function createDiceGame({ onOpen, onClose }) {
  const game = $('dice-game'), invite = $('dice-invite'), keys = $('dice-keys');
  const say = (id, text, attr) => Pento.set($(id), ...text, attr);
  let stage = null, pink = null, white = null;
  let step = 0, solved = false, pairs = [];
  let from = 0, to = 0, movedAt = -1e9, shownAt = -1e9, partyAt = Infinity;
  let place = host.child, stand = [...host.child], last = 0, timer = 0;

  function pose(now) {
    if (!pink || !white) return;
    const t = calm.matches ? 1 : Math.min(1, (now - movedAt) / 950), ease = t * t * (3 - 2 * t);
    const arrive = calm.matches ? 1 : Math.min(1, (now - shownAt) / 350);
    const beat = (now - partyAt) / 380;
    const jump = !calm.matches && beat > 0 && beat < 4 ? Math.abs(Math.sin(Math.PI * beat)) * .5 * (1 - beat / 5) : 0;
    pink.position.set(1.25, -.1 + Math.sin(Math.PI * t) * .55 + jump, 0);
    pink.scale.setScalar(.85 + .15 * arrive);
    pink.quaternion.copy(turn(.3, 0, 0)).multiply(turn(0, -.3 + from + (to - from) * ease, 0))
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
      white = a;
      pink = b;
    } catch (error) {
      // Every question names its number, so the game still works without 3D.
      console.error(error);
      $('dice-stage').hidden = true;
    }
  }

  function button(text, action, className = '') {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = className;
    Pento.set(b, ...text);
    b.onclick = action;
    return b;
  }
  function draw() {
    const now = steps[step], list = $('dice-pairs');
    list.replaceChildren(...pairs.map(([a, b]) => {
      const item = document.createElement('li');
      item.textContent = `${a} + ${b}` + (step > 2 || (now.rule && solved) ? ' = 7' : '');
      return item;
    }));
    if (now.front) say('dice-stage', solved ? (now.last ? words.smile : words.showing(now.answer)) : words.showing(now.front), 'aria-label');
    $('dice-more').hidden = !(now.last && solved);
    // Go-chan has the last word.
    const go = !!(now.last && solved);
    $('dice-say').classList.toggle('from-pink', go);
    say('dice-speaker', go ? words.go : words.mike);
    if (solved) {
      const b = now.last ? button(words.again, start, 'dice-go') : button(words.next, () => show(step + 1), 'dice-go');
      keys.replaceChildren(b);
      b.focus({ preventScroll: true });
    } else {
      keys.replaceChildren(...(now.choices || [1, 2, 3, 4, 5, 6].filter(n => n !== now.front))
        .map(n => button([n, n], event => guess(n, event.currentTarget), 'dice-number')));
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
    if (now.rule) from = to = Math.PI; // Keep showing the 1 that was just found.
    say('dice-say', now.rule ? words.rule : now.last ? words.last : index ? words.ask(now.front) : words.hello(now.front));
    draw();
    keys.focus({ preventScroll: true });
  }
  function guess(n, key) {
    const now = steps[step];
    if (n !== now.answer) {
      key.classList.add('is-tried');
      say('dice-say', now.rule ? words.ruleNo : now.last ? words.lastNo : words.no);
      return;
    }
    solved = true;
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
  }
  function close() {
    if (game.hidden) return;
    clearTimeout(timer);
    stage?.renderer.setAnimationLoop(null);
    game.hidden = true;
    game.parentElement.classList.remove('is-playing');
  }

  say('dice-title', words.title);
  say('dice-more', words.more);
  say('dice-play', words.play);
  say('dice-close', words.close);
  $('dice-play').onclick = open;
  $('dice-close').onclick = () => { close(); invite.hidden = false; onClose(); $('dice-play').focus(); };
  // The Toolbox calls this whenever another tool is chosen.
  return { toolChanged(id) { close(); invite.hidden = id !== 'dice'; } };
}
