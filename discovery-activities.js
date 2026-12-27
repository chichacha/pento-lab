// The small 2D games need no WebGL. Character shapes are supplied by
// characters.json; all arithmetic below uses integer grid coordinates.
const key = ([x, y]) => x + ',' + y;
const shapeKey = cells => cells.map(key).sort().join(';');
const normalize = cells => {
  const minX = Math.min(...cells.map(c => c[0]));
  const minY = Math.min(...cells.map(c => c[1]));
  return cells.map(([x, y]) => [x - minX, y - minY]);
};
// A free pentomino's identity is unchanged by translation, rotation or
// reflection. Compare routes to the authored character cells, not to a
// preassigned list of move sequences.
export function freeShapeKey(cells) {
  const variants = [];
  for (let reflected = 0; reflected < 2; reflected++) {
    let pose = reflected ? cells.map(([x, y]) => [-x, y]) : cells;
    for (let i = 0; i < 4; i++) {
      variants.push(shapeKey(normalize(pose)));
      pose = pose.map(([x, y]) => [-y, x]);
    }
  }
  return variants.sort()[0];
}
const dimensions = cells => [
  Math.max(...cells.map(c => c[0])) + 1,
  Math.max(...cells.map(c => c[1])) + 1
];
const element = (tag, cls, parent) => {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (parent) parent.append(el);
  return el;
};
function copy(parent, tag, cls, en, ja) {
  const el = element(tag, cls, parent);
  Pento.set(el, en, ja);
  return el;
}
function button(parent, id, en, ja, handler, primary = false) {
  const el = copy(parent, 'button', primary ? 'primary-action' : '', en, ja);
  el.type = 'button';
  el.id = id;
  el.onclick = handler;
  return el;
}
function frame(parent, title, hint) {
  const heading = copy(parent, 'h2', '', ...title);
  heading.id = 'experiment-title';
  const scene = element('div', 'play-scene', parent);
  copy(scene, 'p', 'play-instruction', ...hint);
  const controls = element('div', 'controls experiment-controls play-controls', parent);
  const result = element('div', 'play-result', parent);
  result.setAttribute('role', 'status');
  result.setAttribute('aria-atomic', 'true');
  const message = element('p', 'play-message', result);
  return { scene, controls, message };
}
function grid(parent, cols, rows, cls = '') {
  const board = element('div', 'play-grid ' + cls, parent);
  board.style.setProperty('--cols', cols);
  board.style.setProperty('--rows', rows);
  const tiles = new Map();
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
    const tile = element('span', 'play-cell', board);
    tile.dataset.cell = key([x, y]);
    tiles.set(key([x, y]), tile);
  }
  return { board, tiles };
}
function paint(tiles, cells) {
  const filled = new Set(cells.map(key));
  for (const [id, tile] of tiles) tile.classList.toggle('filled', filled.has(id));
}
function routeInk(board) {
  const ink = element('div', 'route-ink', board);
  ink.setAttribute('aria-hidden', 'true');
  return path => {
    ink.replaceChildren();
    for (let i = 1; i < path.length; i++) {
      const [x, y] = path[i - 1], [nx, ny] = path[i];
      const horizontal = y === ny;
      const segment = element('span', 'ink-segment ' + (horizontal ? 'ink-right' : 'ink-down'), ink);
      segment.style.left = ((Math.min(x, nx) + .5) / 3 * 100) + '%';
      segment.style.top = ((Math.min(y, ny) + .5) / 3 * 100) + '%';
    }
  };
}
function unitRuler(parent) {
  const ruler = element('span', 'unit-ruler', parent);
  ruler.setAttribute('aria-hidden', 'true');
  const zero = element('span', '', ruler);
  zero.textContent = '0';
  const one = element('span', '', ruler);
  one.textContent = '1';
  return ruler;
}
function collection(parent, total, {notebook = false, angles = false} = {}) {
  const section = element('section', 'pose-collection', parent);
  const header = element('div', 'collection-heading', section);
  const title = copy(header, 'h3', '', notebook ? 'Routes in my notebook' : 'Your collection', notebook ? 'みちのノート' : 'みつけたよ');
  title.id = 'collection-title';
  section.setAttribute('aria-labelledby', title.id);
  const count = element('span', 'collection-count', header);
  count.id = 'collection-count';
  const shelf = element('div', 'collection-shelf', section);
  const slots = [];
  for (let i = 0; i < total; i++) {
    if (angles && i % 4 === 0) copy(shelf, 'p', 'pose-side-caption', i === 0 ? 'First side' : 'Other side', i === 0 ? 'おもて' : 'うら');
    const card = element('div', 'collection-slot', shelf);
    const miniature = grid(card, 3, 3, 'mini-grid');
    miniature.board.setAttribute('aria-hidden', 'true');
    const marker = element('span', 'empty-slot', card);
    marker.textContent = '?';
    Pento.set(card, 'Not yet found', 'まだ みつけていない', 'aria-label');
    card.setAttribute('role', 'img');
    if (angles) {
      const angle = element('span', 'pose-slot-angle', card);
      angle.textContent = (i % 4 * 90) + '°';
    }
    const routeLetter = notebook ? element('span', 'route-letter', card) : null;
    if (routeLetter) routeLetter.hidden = true;
    slots.push({card, ...miniature, routeLetter, draw: notebook ? routeInk(miniature.board) : null});
  }
  count.textContent = '0 / ' + total;
  return {
    add(index, cells, labels, character = null) {
      const slot = slots[index];
      paint(slot.tiles, cells);
      slot.draw?.(cells);
      slot.card.classList.add('found');
      if (character && slot.routeLetter) {
        slot.card.dataset.character = character.shape;
        slot.card.style.setProperty('--route-color', character.color);
        slot.routeLetter.textContent = character.shape;
        slot.routeLetter.hidden = false;
      }
      Pento.set(slot.card, ...labels, 'aria-label');
      count.textContent = slots.filter(s => s.card.classList.contains('found')).length + ' / ' + total;
    },
    clear() {
      for (const slot of slots) {
        paint(slot.tiles, []);
        slot.draw?.([]);
        slot.card.classList.remove('found');
        delete slot.card.dataset.character;
        slot.card.style.removeProperty('--route-color');
        if (slot.routeLetter) slot.routeLetter.hidden = true;
        Pento.set(slot.card, 'Not yet found', 'まだ みつけていない', 'aria-label');
      }
      count.textContent = '0 / ' + total;
    }
  };
}

export function startU(parent, rawCells, config) {
  const cells = normalize(rawCells);
  const [cols, rows] = dimensions(cells);
  const occupied = new Set(cells.map(key));
  if (cols * rows !== 6 || occupied.size !== 5) throw new Error('Expected the U with a one-square gap');
  const {scene, controls, message} = frame(parent, config.activity,
    ['Use the ruler to compare their widths, then drag or tap the little square into the gap.', 'じょうぎで はばを はかって、ちいさなマスを すきまに いれてみよう。タップでも いいよ。']);
  const measureBar = element('div', 'fit-tools', scene);
  const {board, tiles} = grid(scene, cols, rows, 'fit-board');
  board.id = 'fit-board';
  paint(tiles, cells);
  const gap = [...tiles].find(([id]) => !occupied.has(id));
  const target = element('button', 'play-cell fit-target');
  target.type = 'button';
  target.id = 'fit-target';
  target.dataset.cell = gap[0];
  gap[1].replaceWith(target);
  const targetFace = element('span', 'fit-face', target);
  unitRuler(target);
  const tray = element('div', 'fit-tray', scene);
  const friend = element('button', 'little-square', tray);
  friend.id = 'little-square';
  friend.type = 'button';
  Pento.set(friend, 'Little square. Tap to place it in the gap.', 'ちいさなマス。タップすると すきまに はいるよ。', 'aria-label');
  const friendFace = element('span', 'fit-face', friend);
  friendFace.textContent = '☺';
  unitRuler(friend);
  const measurement = copy(scene, 'p', 'measurement-result', 'Gap: 1 square wide · Friend: 1 square wide', 'すきまも おともだちも、はばは 1マス！');
  measurement.id = 'fit-measurement';
  measurement.hidden = true;
  const equation = element('p', 'fit-equation', scene);
  equation.id = 'fit-equation';
  let fitted = false, measured = false;
  let drag = null, skipClick = false;

  function update() {
    board.classList.toggle('complete', fitted);
    target.classList.toggle('placed', fitted);
    targetFace.textContent = fitted ? '☺' : '+';
    scene.classList.toggle('measuring', measured);
    measurement.hidden = !measured;
    measure.setAttribute('aria-pressed', String(measured));
    Pento.set(measure, measured ? 'Hide ruler' : 'Measure with ruler', measured ? 'じょうぎを しまう' : 'じょうぎで はかる');
    Pento.set(target, fitted ? 'Little square is home' : 'Empty space. Tap to place the little square.',
      fitted ? 'ちいさなマスが はいったよ' : 'すきま。タップすると ちいさなマスが はいるよ。', 'aria-label');
    target.disabled = fitted;
    friend.disabled = fitted;
    tray.hidden = fitted;
    equation.textContent = fitted ? '5 + 1 = 6' : '5 + 1 = ?';
    Pento.set(message,
      fitted ? 'A perfect fit! Five squares and one more make a rectangle of six.' : measured ? 'They match! Try moving the little square into the gap.' : 'A little friend is waiting to join the five squares.',
      fitted ? 'ぴったり！ 5つと1つで、6つのマスの しかくが できたね。' : measured ? 'おなじ おおきさだね！ すきまに いれてみよう。' : '5つのマスに、ちいさなおともだちを いれてあげよう。');
    reset.disabled = !fitted;
  }
  function place() {
    if (fitted) return;
    fitted = true;
    update();
  }
  const measure = button(measureBar, 'fit-measure', 'Measure with ruler', 'じょうぎで はかる', () => {
    measured = !measured;
    update();
  }, true);
  const reset = button(controls, 'fit-reset', 'Try again', 'もういちど', () => {
    fitted = false;
    measured = false;
    update();
  });
  target.onclick = place;
  // Native button activation is the accessible tap/keyboard alternative.
  friend.onclick = event => {
    if (!skipClick || event.detail === 0) place();
    skipClick = false;
  };
  // Pointer capture makes dragging work with a mouse, touch or stylus.
  friend.addEventListener('pointerdown', event => {
    if (event.button !== 0 || fitted || drag) return;
    skipClick = false;
    drag = {id:event.pointerId, x:event.clientX, y:event.clientY, moved:false};
    friend.setPointerCapture(event.pointerId);
  });
  friend.addEventListener('pointermove', event => {
    if (drag?.id !== event.pointerId) return;
    const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
    drag.moved ||= Math.hypot(dx, dy) > 6;
    if (drag.moved) {
      friend.classList.add('dragging');
      friend.style.transform = `translate(${dx}px, ${dy}px)`;
      const bounds = target.getBoundingClientRect();
      target.classList.toggle('over', event.clientX >= bounds.left && event.clientX <= bounds.right &&
        event.clientY >= bounds.top && event.clientY <= bounds.bottom);
    }
  });
  function finish(event, cancelled = false) {
    if (drag?.id !== event.pointerId) return;
    const bounds = target.getBoundingClientRect();
    const hit = event.clientX >= bounds.left && event.clientX <= bounds.right &&
      event.clientY >= bounds.top && event.clientY <= bounds.bottom;
    skipClick = drag.moved || cancelled;
    const dropped = drag.moved && !cancelled && hit;
    drag = null;
    friend.style.transform = '';
    friend.classList.remove('dragging');
    target.classList.remove('over');
    if (dropped) place();
  }
  friend.addEventListener('pointerup', event => finish(event));
  for (const type of ['pointercancel', 'lostpointercapture']) {
    friend.addEventListener(type, event => finish(event, true));
  }
  update();
}

export function startW(parent, rawCells, config, {characters = [], guests = null} = {}) {
  const cells = normalize(rawCells);
  const [cols, rows] = dimensions(cells);
  if (cols !== 3 || rows !== 3 || cells.length !== 5) throw new Error('Expected the five-square W');
  const {scene, controls, message} = frame(parent, config.activity,
    ['Use your pencil to draw each step on the notebook grid.', 'えんぴつで、みぎか したに いっぽずつ みちを かこう。']);
  const {board, tiles} = grid(scene, cols, rows, 'route-board');
  board.id = 'route-board';
  const drawRoute = routeInk(board);
  board.setAttribute('aria-hidden', 'true');
  const readout = element('p', 'step-readout', scene);
  readout.id = 'step-readout';
  const shortest = cols + rows - 2;
  // Count all monotone routes: choose the order of the right/down moves.
  function countRoutes(x, y) {
    if (x === cols - 1 || y === rows - 1) return 1;
    return countRoutes(x + 1, y) + countRoutes(x, y + 1);
  }
  const total = countRoutes(0, 0);
  const shelf = collection(parent, total, {notebook:true});
  const seen = new Set();
  const shapeIndex = new Map(characters.map(character => [freeShapeKey(character.design.cells), character]));
  const foundCounts = new Map();
  const routeName = copy(scene, 'p', 'route-character-name', '', '');
  routeName.id = 'route-character-name';
  routeName.hidden = true;
  let moves = '', path = [[0, 0]], finished = false;
  function update() {
    paint(tiles, path);
    drawRoute(path);
    const last = path.at(-1), lastKey = key(last), goal = key([cols - 1, rows - 1]);
    for (const [id, tile] of tiles) {
      tile.classList.toggle('walker', id === lastKey);
      tile.classList.toggle('destination', id === goal);
      tile.replaceChildren();
      if (id === lastKey || id === goal) {
        const marker = element('span', id === lastKey ? 'route-marker' : 'route-star', tile);
        marker.textContent = id === lastKey && !finished ? '✎' : '★';
      }
    }
    Pento.set(readout, `${moves.length} ${moves.length === 1 ? 'step' : 'steps'}`, `${moves.length} ほ`);
    right.disabled = finished || last[0] === cols - 1;
    down.disabled = finished || last[1] === rows - 1;
    again.disabled = !moves.length;
    clear.disabled = !seen.size && !moves.length;
  }
  function step(dir) {
    if (finished) return;
    const [x, y] = path.at(-1);
    const next = dir === 'R' ? [x + 1, y] : [x, y + 1];
    if (next[0] >= cols || next[1] >= rows) return;
    moves += dir;
    path.push(next);
    finished = moves.length === shortest;
    if (finished) {
      const character = shapeIndex.get(freeShapeKey(path));
      if (character) {
        board.style.setProperty('--route-color', character.color);
        board.dataset.character = character.shape;
        routeName.hidden = false;
        routeName.style.setProperty('--route-color', character.color);
        Pento.set(routeName, character.shape + ' · ' + character.name_en, character.shape + ' · ' + character.name_ja);
      }
      const isNew = !seen.has(moves);
      if (isNew) {
        seen.add(moves);
        const en = [...moves].map(d => d === 'R' ? 'right' : 'down').join(', ');
        const ja = [...moves].map(d => d === 'R' ? 'みぎ' : 'した').join('、');
        const nameEn = character ? character.name_en + ' (' + character.shape + '): ' : '';
        const nameJa = character ? character.name_ja + '（' + character.shape + '）：' : '';
        shelf.add(seen.size - 1, path, [nameEn + 'Route: ' + en, nameJa + 'みち：' + ja], character);
        if (character) {
          foundCounts.set(character.shape, (foundCounts.get(character.shape) ?? 0) + 1);
          guests?.find(character);
        }
      }
      if (!isNew) Pento.set(message, 'This route is already in our notebook. Can you find another?', 'このみちは ノートに あるね。ちがうみちを ためそう！');
      else if (seen.size === total) {
        const counts = [...foundCounts].sort(([a], [b]) => a.localeCompare(b)).map(([id, n]) => id + ' × ' + n).join(' · ');
        const summary = counts ? ' ' + counts + '.' : '';
        Pento.set(message, `All ${total} routes!${summary} Every one takes ${shortest} steps.`, `${total}つのみちを みつけたね！ ${counts ? counts + '。' : ''}どれも ${shortest}ほだよ。`);
      } else if (character) Pento.set(message, `Hello, ${character.name_en}! ${shortest} steps to the star.`, `${character.name_ja}、みつけたよ！ ${shortest}ほで ついたね。`);
      else Pento.set(message, `${shortest} steps! A new route for our notebook.`, `${shortest}ほで ついたよ！ ノートに かいておこう。`);
    } else Pento.set(message, 'One step at a time!', 'いっぽずつ！');
    update();
  }
  function restart() {
    moves = '';
    path = [[0, 0]];
    finished = false;
    board.style.removeProperty('--route-color');
    delete board.dataset.character;
    routeName.hidden = true;
    Pento.set(message, 'Ready to walk to the star?', 'おほしさままで あるこう！');
    update();
  }
  const right = button(controls, 'route-right', 'Right →', 'みぎ →', () => step('R'), true);
  const down = button(controls, 'route-down', 'Down ↓', 'した ↓', () => step('D'), true);
  const again = button(controls, 'route-again', 'Another route', 'もういちど', restart);
  const clear = button(controls, 'route-clear', 'Clear collection', 'はじめから', () => {
    seen.clear();
    foundCounts.clear();
    guests?.clear();
    shelf.clear();
    restart();
  });
  restart();
}

export function startF(parent, rawCells, config) {
  const start = normalize(rawCells);
  const turn = cells => normalize(cells.map(([x, y]) => [-y, x]));
  // Turn over about the horizontal axis: keep columns, swap top/bottom rows.
  const flip = cells => normalize(cells.map(([x, y]) => [x, -y]));
  const possible = new Set();
  for (let reflected = 0; reflected < 2; reflected++) {
    let pose = reflected ? flip(start) : start;
    for (let i = 0; i < 4; i++) {
      possible.add(shapeKey(pose));
      pose = turn(pose);
    }
  }
  if (possible.size !== 8) throw new Error('Expected eight distinct F poses');
  const {scene, controls, message} = frame(parent, config.activity,
    ['Turn 90° at a time, or flip top to bottom. Each side starts at 0°.', '90どずつ まわそう。うえと したを ひっくりかえすと、うらのポーズも みつかるよ。']);
  const instrument = element('div', 'fidget-instrument', scene);
  const {board, tiles} = grid(instrument, 3, 3, 'fidget-board');
  board.id = 'fidget-board';
  board.setAttribute('role', 'img');
  const guide = element('div', 'angle-guide', instrument);
  const dial = element('div', 'quarter-dial', guide);
  dial.setAttribute('aria-hidden', 'true');
  for (let i = 0; i < 4; i++) {
    const label = element('span', 'dial-tick tick-' + i, dial);
    label.textContent = i * 90 + '°';
  }
  const hand = element('span', 'dial-hand', dial);
  const readout = element('p', 'angle-value', guide);
  readout.id = 'pose-angle';
  const side = element('p', 'angle-side', guide);
  side.id = 'pose-side';
  const shelf = collection(parent, possible.size, {angles:true});
  const seen = new Set();
  let pose = start, quarter = 0, reflected = false, run = 0, handAngle = 0;
  const mod = n => (n % 4 + 4) % 4;
  function show(fullTurn = false, snap = false) {
    paint(tiles, pose);
    const id = shapeKey(pose);
    const fresh = !seen.has(id);
    const degrees = quarter * 90;
    const enSide = reflected ? 'Other side' : 'First side';
    const jaSide = reflected ? 'うら' : 'おもて';
    if (fresh) {
      seen.add(id);
      // A rotation is relative to the starting pose on the current side.
      const slot = (reflected ? 4 : 0) + quarter;
      shelf.add(slot, pose, [enSide + ', ' + degrees + '°', jaSide + '、' + degrees + '°']);
    }
    if (snap) hand.classList.add('instant');
    hand.style.transform = `rotate(${handAngle}deg)`;
    if (snap) { void hand.offsetWidth; hand.classList.remove('instant'); }
    readout.textContent = degrees + '°';
    Pento.set(side, enSide, jaSide);
    Pento.set(board, enSide + ', ' + degrees + '°', jaSide + '、' + degrees + '°', 'aria-label');
    if (fresh && seen.size === possible.size) Pento.set(message, 'You found all eight poses!', '8つのポーズ、ぜんぶ みつけたね！');
    else if (fullTurn) Pento.set(message, '360°! One full turn brings the same pose back.', '360ど！ ひとまわりして おなじポーズに もどったね。');
    else if (fresh) Pento.set(message, 'A new pose!', 'あたらしいポーズだね！');
    else Pento.set(message, 'We have seen this pose before.', 'このポーズは みつけたね。');
    clear.disabled = seen.size === 1 && !reflected && quarter === 0;
  }
  function rotate(dir) {
    pose = dir > 0 ? turn(pose) : turn(turn(turn(pose)));
    quarter = mod(quarter + dir);
    handAngle += 90 * dir;
    run = Math.sign(run) === dir ? run + dir : dir;
    show(Math.abs(run) % 4 === 0);
  }
  const left = button(controls, 'pose-left', '↶ 90° left', '↶ 90ど', () => rotate(-1));
  const right = button(controls, 'pose-right', '90° right ↷', '90ど ↷', () => rotate(1), true);
  Pento.set(left, 'Turn left 90 degrees', 'ひだりに 90ど まわす', 'aria-label');
  Pento.set(right, 'Turn right 90 degrees', 'みぎに 90ど まわす', 'aria-label');
  const flipButton = button(controls, 'pose-flip', '↕ Flip over', '↕ ひっくりかえす', () => {
    pose = flip(pose);
    reflected = !reflected;
    // Reflection across the horizontal axis reverses the angle relative
    // to the flipped starting shape (R^q F = F R^-q).
    quarter = mod(-quarter);
    handAngle = quarter * 90;
    run = 0;
    show(false, true);
  }, true);
  Pento.set(flipButton, 'Flip top to bottom', 'うえと したを ひっくりかえす', 'aria-label');
  const clear = button(controls, 'pose-clear', 'Clear collection', 'はじめから', () => {
    seen.clear();
    shelf.clear();
    pose = start;
    quarter = run = handAngle = 0;
    reflected = false;
    show(false, true);
  });
  show();
}
