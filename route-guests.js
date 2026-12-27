// A new friend is revealed only after the notebook records its shape.
// Each card and GLB preview is created at most once per visit.
export function createRouteGuests(parent) {
  const element = (tag, cls, container) => {
    const el = document.createElement(tag);
    el.className = cls;
    container.append(el);
    return el;
  };
  const panel = element('section', 'route-guests', parent);
  panel.id = 'route-guests';
  panel.hidden = true;
  const heading = element('h2', 'guest-heading', panel);
  heading.id = 'guest-heading';
  Pento.set(heading, 'Friends we found', 'みちで みつけた なかまたち');
  panel.setAttribute('aria-labelledby', heading.id);
  const shelf = element('div', 'guest-shelf', panel);
  const cards = new Map();

  async function loadPreview(view, fallback, character) {
    try {
      const { THREE, model, displayAsset, createStage } = await import('./scene.js');
      const asset = displayAsset(await model(character.shape), 3.4);
      asset.rotation.set(-.1, .2, 0);
      const stage = createStage(view);
      const bounds = new THREE.Box3().setFromObject(asset);
      const size = bounds.getSize(new THREE.Vector3());
      asset.position.sub(bounds.getCenter(new THREE.Vector3()));
      stage.scene.add(asset);
      const render = () => {
        if (!view.clientWidth || !view.clientHeight) return;
        stage.fit(size.x * 1.18, size.y * 1.18);
        stage.renderer.render(stage.scene, stage.camera);
      };
      const observer = new ResizeObserver(() => requestAnimationFrame(render));
      observer.observe(view);
      render();
      fallback.hidden = true;
      view.dataset.preview = 'ready';
    } catch (error) {
      // The colored pentomino silhouette and link remain usable without 3D.
      view.querySelector('canvas')?.remove();
      view.dataset.preview = 'fallback';
      console.warn('Guest preview unavailable:', character.shape, error);
    }
  }

  function makeCard(character) {
    const link = element('a', 'route-guest-card', shelf);
    link.href = 'models.html#' + character.shape;
    link.dataset.character = character.shape;
    link.style.setProperty('--guest-color', character.color);
    const view = element('div', 'guest-preview stage', link);
    view.setAttribute('aria-hidden', 'true');
    const fallback = element('div', 'guest-fallback', view);
    const cells = character.design.cells;
    const maxX = Math.max(...cells.map(c => c[0])), maxY = Math.max(...cells.map(c => c[1]));
    fallback.style.setProperty('--cols', maxX + 1);
    fallback.style.setProperty('--rows', maxY + 1);
    for (const [x, y] of cells) {
      const tile = element('span', 'guest-tile', fallback);
      tile.style.gridColumn = x + 1;
      tile.style.gridRow = y + 1;
    }
    const name = element('span', 'guest-name', link);
    Pento.set(name, character.shape + ' · ' + character.name_en, character.shape + ' · ' + character.name_ja);
    const arrow = element('span', 'guest-arrow', link);
    arrow.textContent = '→';
    arrow.setAttribute('aria-hidden', 'true');
    cards.set(character.shape, link);
    loadPreview(view, fallback, character);
    return link;
  }

  return {
    find(character) {
      if (!character || character.shape === 'W') return;
      panel.hidden = false;
      const card = cards.get(character.shape) ?? makeCard(character);
      card.hidden = false;
    },
    clear() {
      panel.hidden = true;
      for (const card of cards.values()) card.hidden = true;
    }
  };
}
