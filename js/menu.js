/* The same menu on every page. To add or rename a page, change only this list.
 * Use it as the first thing in <body>, after i18n.js:  <script src="js/menu.js"></script>
 */
(() => {
  'use strict';
  const pages = [
    // file, English, Japanese
    ['apps.html', 'Apps', 'アプリ'],
    ['models.html', 'The twelve', '12人の仲間'],
    ['town.html', 'Pento Town', 'ペントタウン'],
    ['castles.html', 'Castles', 'お城'],
    ['puzzle.html', 'Hint Gallery', 'ヒントギャラリー'],
    ['gomasu_utility_2d.html', 'PentoFigure', 'PentoFigure'],
    ['gomasu_utility_3d.html', 'PentoStack', 'PentoStack']
  ];
  const here = location.pathname.split('/').pop() || 'index.html';

  function link(file, en, ja) {
    const a = document.createElement('a');
    a.href = file;
    if (file === here) a.setAttribute('aria-current', 'page');
    Pento.set(a, en, ja);
    return a;
  }

  const menu = document.createElement('nav');
  menu.className = 'site-menu';
  Pento.set(menu, 'Pento Lab pages', 'Pento Labのページ', 'aria-label');

  const home = link('index.html', 'Pento Lab');
  home.className = 'site-menu-home';

  const list = document.createElement('ul');
  for (const page of pages) {
    const item = document.createElement('li');
    item.append(link(...page));
    list.append(item);
  }

  const language = document.createElement('div');
  language.dataset.languageSwitch = ''; // i18n.js puts the two buttons in here.

  const row = document.createElement('div');
  row.className = 'site-menu-row';
  row.append(home, list, language);
  menu.append(row);
  document.currentScript.before(menu);
})();
