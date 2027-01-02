/* The same menu on every page, and the drawing tools at the bottom.
 * To add or rename a page, change only these lists.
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
    ['puzzle.html', 'Hint Gallery', 'ヒントギャラリー']
  ];
  // The drawing tools are for makers, so they sit quietly at the bottom of every page.
  const tools = [
    ['gomasu_utility_2d.html', 'PentoFigure'],
    ['gomasu_utility_3d.html', 'PentoStack'],
    ['https://shonan-mlab.com/tool/PentoDraw/', 'PentoDraw']
  ];
  const here = location.pathname.split('/').pop() || 'index.html';

  function link(file, en, ja) {
    const a = document.createElement('a');
    a.href = file;
    if (file === here) a.setAttribute('aria-current', 'page');
    if (en) Pento.set(a, en, ja);
    return a;
  }

  // The logo, which leads home. All its versions are in brand/.
  function logo(className) {
    const a = link('index.html');
    a.className = className;
    const image = document.createElement('img');
    image.src = 'brand/logo-horizontal/pento-lab-horizontal-navy.svg';
    image.width = 5154;
    image.height = 1040;
    image.alt = 'Pento Lab';
    a.append(image);
    return a;
  }

  const menu = document.createElement('nav');
  menu.className = 'site-menu';
  Pento.set(menu, 'Pento Lab pages', 'Pento Labのページ', 'aria-label');

  const home = logo('site-menu-home');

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

  const footer = document.createElement('nav');
  footer.className = 'site-tools';
  const label = document.createElement('span');
  label.id = 'site-tools-label';
  Pento.set(label, 'Drawing tools', 'お絵描きの道具');
  footer.setAttribute('aria-labelledby', label.id);
  footer.append(logo('site-tools-home'), label, ...tools.map((tool) => link(...tool)));
  document.addEventListener('DOMContentLoaded', () => document.body.append(footer));
})();

/* Visitor statistics, without cookies: https://pentolab.goatcounter.com
 * Only the live site is counted. To leave out your own visits, open any page with #toggle-goatcounter.
 */
(() => {
  'use strict';
  if (!/^(www\.)?shonan-mlab\.com$/.test(location.hostname)) return;
  // Count /prom/ and /prom/index.html as one page, and ignore ?lang= and the like.
  window.goatcounter = {path: (path) => path.split('?')[0].replace(/index\.html$/, '')};
  const script = document.createElement('script');
  script.async = true;
  script.src = 'https://gc.zgo.at/count.js';
  script.dataset.goatcounter = 'https://pentolab.goatcounter.com/count';
  document.head.append(script);
})();
