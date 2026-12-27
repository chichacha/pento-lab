// The small 2D games need no WebGL. Character shapes are supplied by
// characters.json; all arithmetic below uses integer grid coordinates.
const key = ([x, y]) => x + ',' + y;
const shapeKey = cells => cells.map(key).sort().join(';');
const normalize = cells => {
  const minX = Math.min(...cells.map(c => c[0]));
  const minY = Math.min(...cells.map(c => c[1]));
  return cells.map(([x, y]) => [x - minX, y - minY]);
};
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
function collection(parent, total) {
  const section = element('section', 'pose-collection', parent);
  const header = element('div', 'collection-heading', section);
  const title = copy(header, 'h3', '', 'Your collection', 'みつけたよ');
  title.id = 'collection-title';
  section.setAttribute('aria-labelledby', title.id);
  const count = element('span', 'collection-count', header);
  count.id = 'collection-count';
  const shelf = element('div', 'collection-shelf', section);
  const slots = [];
  for (let i = 0; i < total; i++) {
    const card = element('div', 'collection-slot', shelf);
    const miniature = grid(card, 3, 3, 'mini-grid');
    miniature.board.setAttribute('aria-hidden', 'true');
    const marker = element('span', 'empty-slot', card);
    marker.textContent = '?';
    Pento.set(card, 'Not yet found', 'まだ みつけていない', 'aria-label');
    card.setAttribute('role', 'img');
    slots.push({card, ...miniature});
  }
  count.textContent = '0 / ' + total;
  return {
    add(index, cells, labels) {
      const slot = slots[index];
      paint(slot.tiles, cells);
      slot.card.classList.add('found');
      Pento.set(slot.card, ...labels, 'aria-label');
      count.textContent = (index + 1) + ' / ' + total;
    },
    clear() {
      for (const slot of slots) {
        paint(slot.tiles, []);
        slot.card.classList.remove('found');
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
    ['Drag the little square into the gap, or tap either one.', 'ちいさなマスを すきまに はこんでね。タップしても いいよ。']);
  const {board, tiles} = grid(scene, cols, rows, 'fit-board');
  board.id = 'fit-board';
  paint(tiles, cells);
  const gap = [...tiles].find(([id]) => !occupied.has(id));
  const target = element('button', 'play-cell fit-target');
  target.type = 'button';
  target.id = 'fit-target';
  target.dataset.cell = gap[0];
  gap[1].replaceWith(target);
  const tray = element('div', 'fit-tray', scene);
  const friend = element('button', 'little-square', tray);
  friend.id = 'little-square';
  friend.type = 'button';
  Pento.set(friend, 'Little square. Tap to place it in the gap.', 'ちいさなマス。タップすると すきまに はいるよ。', 'aria-label');
  friend.textContent = '☺';
  const equation = element('p', 'fit-equation', scene);
  equation.id = 'fit-equation';
  let fitted = false;
  let drag = null, skipClick = false;

  function update() {
    board.classList.toggle('complete', fitted);
    target.classList.toggle('placed', fitted);
    target.textContent = fitted ? '☺' : '+';
    Pento.set(target, fitted ? 'Little square is home' : 'Empty space. Tap to place the little square.',
      fitted ? 'ちいさなマスが はいったよ' : 'すきま。タップすると ちいさなマスが はいるよ。', 'aria-label');
    target.disabled = fitted;
    friend.disabled = fitted;
    tray.hidden = fitted;
    equation.textContent = fitted ? '5 + 1 = 6' : '5 + 1 = ?';
    Pento.set(message,
      fitted ? 'A perfect fit! Five squares and one more make a rectangle of six.' : 'A little friend is waiting to join the five squares.',
      fitted ? 'ぴったり！ 5つと1つで、6つのマスの しかくが できたね。' : '5つのマスに、ちいさなおともだちを いれてあげよう。');
    reset.disabled = !fitted;
  }
  function place() {
    if (fitted) return;
    fitted = true;
    update();
  }
  const reset = button(controls, 'fit-reset', 'Try again', 'もういちど', () => {
    fitted = false;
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

export function startW(parent, rawCells, config) {
  const cells = normalize(rawCells);
  const [cols, rows] = dimensions(cells);
  if (cols !== 3 || rows !== 3 || cells.length !== 5) throw new Error('Expected the five-square W');
  const {scene, controls, message} = frame(parent, config.activity,
    ['Take steps to the right or down. Can you find a new route?', 'みぎと したに いっぽずつ。ちがうみちも みつけられるかな？']);
  const {board, tiles} = grid(scene, cols, rows, 'route-board');
  board.id = 'route-board';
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
  const shelf = collection(parent, total);
  const seen = new Set();
  let moves = '', path = [[0, 0]], finished = false;
  function update() {
    paint(tiles, path);
    const last = path.at(-1), lastKey = key(last), goal = key([cols - 1, rows - 1]);
    for (const [id, tile] of tiles) {
      tile.classList.toggle('walker', id === lastKey);
      tile.classList.toggle('destination', id === goal);
      tile.textContent = id === lastKey ? (finished ? '★' : 'W') : id === goal ? '★' : '';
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
      const isNew = !seen.has(moves);
      if (isNew) {
        seen.add(moves);
        const en = [...moves].map(d => d === 'R' ? 'right' : 'down').join(', ');
        const ja = [...moves].map(d => d === 'R' ? 'みぎ' : 'した').join('、');
        shelf.add(seen.size - 1, path, ['Route: ' + en, 'みち：' + ja]);
      }
      if (!isNew) Pento.set(message, 'We know this route! Can you find another?', 'このみちは みつけたね。ちがうみちを ためそう！');
      else if (seen.size === total) Pento.set(message, `All ${total} routes! Every one takes ${shortest} steps.`, `${total}つのみち、ぜんぶ みつけたね！ どれも ${shortest}ほだよ。`);
      else Pento.set(message, `${shortest} steps! A new route to the star.`, `${shortest}ほで ついたよ！ あたらしいみちを みつけたね。`);
    } else Pento.set(message, 'One step at a time!', 'いっぽずつ！');
    update();
  }
  function restart() {
    moves = '';
    path = [[0, 0]];
    finished = false;
    Pento.set(message, 'Ready to walk to the star?', 'おほしさままで あるこう！');
    update();
  }
  const right = button(controls, 'route-right', 'Right →', 'みぎ →', () => step('R'), true);
  const down = button(controls, 'route-down', 'Down ↓', 'した ↓', () => step('D'), true);
  const again = button(controls, 'route-again', 'Another route', 'もういちど', restart);
  const clear = button(controls, 'route-clear', 'Clear collection', 'はじめから', () => {
    seen.clear();
    shelf.clear();
    restart();
  });
  restart();
}

export function startF(parent, rawCells, config) {
  const start = normalize(rawCells);
  const turn = cells => normalize(cells.map(([x, y]) => [-y, x]));
  const flip = cells => normalize(cells.map(([x, y]) => [-x, y]));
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
    ['Turn or flip the shape. How many different poses can you find?', 'まわしたり、ひっくりかえしたり。ちがうポーズを みつけてね。']);
  const {board, tiles} = grid(scene, 3, 3, 'fidget-board');
  board.id = 'fidget-board';
  board.setAttribute('role', 'img');
  const shelf = collection(parent, possible.size);
  const seen = new Map();
  let pose = start;
  function show() {
    paint(tiles, pose);
    const id = shapeKey(pose);
    const fresh = !seen.has(id);
    if (fresh) {
      const number = seen.size + 1;
      seen.set(id, number);
      shelf.add(number - 1, pose, [`Pose ${number}`, `ポーズ ${number}`]);
    }
    const number = seen.get(id);
    Pento.set(board, `Pose ${number}`, `ポーズ ${number}`, 'aria-label');
    if (fresh && seen.size === possible.size) Pento.set(message, 'You found all eight poses!', '8つのポーズ、ぜんぶ みつけたね！');
    else if (fresh) Pento.set(message, 'A new pose!', 'あたらしいポーズだね！');
    else Pento.set(message, 'We have seen this pose before.', 'このポーズは みつけたね。');
    clear.disabled = seen.size === 1;
  }
  button(controls, 'pose-left', '↶ Turn left', '↶ ひだり', () => {
    pose = turn(turn(turn(pose)));
    show();
  });
  button(controls, 'pose-right', 'Turn right ↷', 'みぎ ↷', () => { pose = turn(pose); show(); }, true);
  button(controls, 'pose-flip', '⇄ Flip', '⇄ ひっくりかえす', () => { pose = flip(pose); show(); }, true);
  const clear = button(controls, 'pose-clear', 'Clear collection', 'はじめから', () => {
    seen.clear();
    shelf.clear();
    pose = start;
    show();
  });
  show();
}
