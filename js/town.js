// Pento Town: a data-driven film, image gallery and Short episodes.
const $ = selector => document.querySelector(selector);
const gallery = $('#town-gallery');
const overview = $('#town-overview');
const overviewPhotos = $('#town-overview-photos');
const overviewOptions = $('#town-overview-options');
let galleryImages = [];
let activeImageIndex = 0;
const status = $('#town-status');
const episodes = $('#episode-gallery');
const episodeStatus = $('#episodes-status');
const openingPlayer = $('#opening-player');
const dialog = $('#town-dialog');
const episodeDialog = $('#episode-dialog');
const episodePlayer = $('#episode-player');

const localize = (element, copy, attr = null) =>
  Pento.set(element, copy.en, copy.ja ?? copy.en, attr);
const pair = (en, ja) => ({ en, ja });
const timeLabels = {
  day: pair('Daylight', '昼'),
  sunset: pair('Sunset', '夕暮れ'),
  night: pair('Night', '夜')
};
const youtubeID = value => typeof value === 'string' && /^[\w-]{11}$/.test(value);
const watchUrl = (id, short = false) =>
  short ? 'https://www.youtube.com/shorts/' + id : 'https://www.youtube.com/watch?v=' + id;

// New static copy belongs to this page rather than the shared translation dictionary.
for (const el of document.querySelectorAll('[data-ja]')) {
  Pento.set(el, el.dataset.en, el.dataset.ja);
}

function element(tag, className) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  return el;
}

function showDialog(target, fallback) {
  if (typeof target.showModal === 'function') target.showModal();
  else location.href = fallback;
}

function configureDialog(target, closeButton) {
  closeButton.addEventListener('click', () => target.close());
  target.addEventListener('click', event => {
    if (event.target !== target) return;
    const bounds = target.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) target.close();
  });
}
configureDialog(dialog, $('#town-close'));
localize(overviewOptions, pair('Choose the time of day', '時間帯を選ぶ'), 'aria-label');
localize($('#town-image-prev'), pair('Previous photo', '前の写真'), 'aria-label');
localize($('#town-image-next'), pair('Next photo', '次の写真'), 'aria-label');
$('#town-image-prev').addEventListener('click', () => stepImage(-1));
$('#town-image-next').addEventListener('click', () => stepImage(1));
dialog.addEventListener('keydown', event => {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault();
    stepImage(event.key === 'ArrowLeft' ? -1 : 1);
  }
});
configureDialog(episodeDialog, $('#episode-close'));
// Removing the iframe also stops the episode after closing the dialog.
episodeDialog.addEventListener('close', () => episodePlayer.replaceChildren());

function iframeFor(id, title, autoplay = true) {
  const frame = element('iframe');
  localize(frame, title, 'title');
  frame.src = 'https://www.youtube-nocookie.com/embed/' + id +
    '?rel=0&playsinline=1' + (autoplay ? '&autoplay=1' : '');
  frame.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
  frame.allowFullscreen = true;
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  return frame;
}

function playOverlay(button) {
  const icon = element('span', 'town-play-icon');
  icon.setAttribute('aria-hidden', 'true');
  button.append(icon);
}

function renderOpening(opening) {
  if (!opening || !youtubeID(opening.youtubeId)) {
    Pento.set($('#opening-status'), 'Opening film coming soon.', 'オープニングは制作中です。');
    return;
  }
  const [w, h] = opening.aspectRatio || [16, 10];
  if (Number.isFinite(w) && Number.isFinite(h) && w > 0 && h > 0) {
    openingPlayer.style.aspectRatio = w + ' / ' + h;
    if (w < h) openingPlayer.style.maxWidth = 'min(100%, 360px)';
  }
  const title = opening.title || pair('Pento Town opening film', 'ペントタウン オープニング');
  const button = element('button', 'town-opening-play');
  button.type = 'button';
  localize(button, opening.placeholder
    ? pair('Play the preview video', '仮の映像を再生')
    : pair('Play opening film', 'オープニングを再生'), 'aria-label');
  if (opening.poster) {
    const img = element('img');
    img.alt = ''; // The button already has a descriptive accessible label.
    img.src = opening.poster;
    img.fetchPriority = 'high';
    img.addEventListener('error', () => img.remove(), { once: true });
    button.append(img);
  }
  playOverlay(button);
  button.addEventListener('click', () => {
    const frame = iframeFor(opening.youtubeId, opening.placeholder
      ? pair('Opening film preview video', 'オープニングの仮映像') : title);
    openingPlayer.replaceChildren(frame);
    frame.focus();
  });
  openingPlayer.replaceChildren(button);
  const watch = $('#opening-watch');
  watch.href = watchUrl(opening.youtubeId);
  watch.hidden = false;
  $('#opening-note').hidden = !opening.placeholder;
}

function updateLightbox(entry) {
  localize($('#town-dialog-title'), entry.title);
  localize($('#town-dialog-caption'), entry.caption);
  localize($('#town-dialog-image'), entry.alt, 'alt');
  $('#town-dialog-image').src = entry.image;
  $('#town-full-image').href = entry.image;
  $('#town-image-count').textContent = (activeImageIndex + 1) + ' / ' + galleryImages.length;
  $('#town-image-prev').disabled = galleryImages.length < 2;
  $('#town-image-next').disabled = galleryImages.length < 2;
}

function openImage(entry) {
  activeImageIndex = Math.max(0, galleryImages.findIndex(image => image.id === entry.id));
  updateLightbox(entry);
  showDialog(dialog, entry.image);
}

function stepImage(direction) {
  if (!galleryImages.length) return;
  activeImageIndex = (activeImageIndex + direction + galleryImages.length) % galleryImages.length;
  updateLightbox(galleryImages[activeImageIndex]);
}

function placeholder() {
  const container = element('div', 'town-placeholder');
  container.setAttribute('aria-hidden', 'true');
  container.append(element('span', 'town-placeholder-mark'));
  return container;
}

function mediaRatio(el, entry) {
  const w = entry.width || 1536;
  const h = entry.height || 864;
  el.style.aspectRatio = w + ' / ' + h;
}

function renderEntry(entry, index) {
  const figure = element('figure', 'town-card');
  figure.id = entry.id;
  if (entry.group === 'overview') figure.classList.add('town-overview-card');
  if (entry.layout === 'wide') figure.classList.add('town-card-wide');
  if (entry.image) {
    const button = element('button', 'town-image-button');
    button.type = 'button';
    mediaRatio(button, entry);
    localize(button, pair('View larger: ' + entry.title.en, entry.title.ja + 'をおおきくみる'), 'aria-label');
    const img = element('img');
    localize(img, entry.alt, 'alt');
    img.width = entry.width || 1536;
    img.height = entry.height || 864;
    img.loading = index === 0 ? 'eager' : 'lazy';
    img.decoding = 'async';
    const label = element('span', 'town-view-label');
    Pento.set(label, 'View larger', '拡大する');
    img.addEventListener('error', () => {
      const message = element('div', 'town-image-error');
      mediaRatio(message, entry);
      Pento.set(message, 'This image could not be loaded.', 'えをよみこめませんでした。');
      button.replaceWith(message);
    }, { once: true });
    button.append(img, label);
    button.addEventListener('click', () => openImage(entry));
    img.src = entry.image;
    figure.append(button);
  } else {
    const empty = placeholder();
    mediaRatio(empty, entry);
    figure.append(empty);
  }
  const caption = element('figcaption');
  const heading = element('div', 'town-caption-heading');
  const title = element('h3');
  localize(title, entry.title);
  heading.append(title);
  if (entry.group !== 'overview' && timeLabels[entry.timeOfDay]) {
    const time = element('span', 'town-photo-time');
    localize(time, timeLabels[entry.timeOfDay]);
    heading.append(time);
  }
  if (entry.date && !Number.isNaN(Date.parse(entry.date))) {
    const date = element('time');
    date.dateTime = entry.date;
    const timestamp = new Date(entry.date + 'T00:00:00Z');
    const format = locale => new Intl.DateTimeFormat(locale, {
      year: 'numeric', month: 'long', timeZone: 'UTC'
    }).format(timestamp);
    Pento.set(date, format('en'), format('ja'));
    heading.append(date);
  }
  const description = element('p');
  localize(description, entry.caption || pair('Planned render', '制作予定'));
  caption.append(heading, description);
  figure.append(caption);
  return figure;
}

function renderTownGallery(entries) {
  galleryImages = entries.filter(entry => entry.image);
  const islandViews = entries.filter(entry => entry.group === 'overview' && entry.image);
  const landmarks = entries.filter(entry => !islandViews.includes(entry));

  if (islandViews.length) {
    const photos = islandViews.map(renderEntry);
    const buttons = islandViews.map(entry => {
      const button = element('button', 'town-overview-option');
      button.type = 'button';
      button.setAttribute('aria-controls', entry.id);
      const image = element('img');
      image.alt = '';
      image.width = entry.width;
      image.height = entry.height;
      image.src = entry.image;
      image.decoding = 'async';
      const label = element('span');
      localize(label, timeLabels[entry.timeOfDay] || entry.title);
      button.append(image, label);
      return button;
    });
    const selectView = index => {
      photos.forEach((photo, i) => { photo.hidden = index !== i; });
      buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(index === i)));
    };
    buttons.forEach((button, i) => button.addEventListener('click', () => selectView(i)));
    overviewPhotos.replaceChildren(...photos);
    overviewOptions.replaceChildren(...buttons);
    selectView(0);
    overview.hidden = false;
  }
  if (landmarks.length) {
    gallery.replaceChildren(...landmarks.map(renderEntry));
    $('#town-landmarks').hidden = false;
  }
}

function openEpisode(entry) {
  localize($('#episode-dialog-title'), entry.title);
  $('#episode-watch').href = watchUrl(entry.youtubeId, true);
  episodePlayer.replaceChildren(iframeFor(entry.youtubeId, entry.title));
  showDialog(episodeDialog, watchUrl(entry.youtubeId, true));
}

function renderEpisode(entry) {
  const card = element('figure', 'town-episode-card');
  card.id = entry.id;
  const cover = element('div', 'town-episode-cover');
  const available = youtubeID(entry.youtubeId);
  if (available) {
    const button = element('button', 'town-episode-play');
    button.type = 'button';
    Pento.set(button, 'Play ' + entry.title.en, entry.title.ja + 'を再生', 'aria-label');
    const img = element('img');
    img.alt = '';
    img.loading = 'lazy';
    img.src = entry.thumbnail || 'https://i.ytimg.com/vi/' + entry.youtubeId + '/hqdefault.jpg';
    img.addEventListener('error', () => img.remove(), { once: true });
    button.append(img);
    playOverlay(button);
    button.addEventListener('click', () => openEpisode(entry));
    cover.append(button);
  } else {
    cover.append(placeholder());
  }
  const caption = element('figcaption');
  const title = element('h3');
  localize(title, entry.title);
  const note = element('p');
  localize(note, available
    ? (entry.description || pair('YouTube Short', 'YouTube ショート'))
    : pair('Coming soon', '準備中'));
  const meta = element('div', 'town-episode-meta');
  const number = 'EP' + String(entry.number).padStart(2, '0');
  const duration = entry.durationSeconds;
  if (Number.isFinite(duration) && duration > 0) {
    Pento.set(meta, number + ' · ' + duration + 's', number + ' · ' + duration + '秒');
  } else {
    meta.textContent = number;
  }
  caption.append(meta, title, note);
  card.append(cover, caption);
  return card;
}

async function loadTown() {
  try {
    const response = await fetch('data/town.json');
    if (!response.ok) throw new Error('Could not load town.json');
    const config = await response.json();
    renderOpening(config.opening);
    if (Array.isArray(config.entries) && config.entries.length) {
      renderTownGallery(config.entries);
      status.hidden = true;
    } else {
      Pento.set(status, 'The town is still taking shape. Come back soon!', 'まだまちづくりのとちゅうだよ。またみにきてね！');
    }
    if (Array.isArray(config.episodes) && config.episodes.length) {
      episodes.replaceChildren(...config.episodes.map(renderEpisode));
      episodeStatus.hidden = true;
    } else {
      Pento.set(episodeStatus, 'Episodes coming soon.', 'エピソードは準備中です。');
    }
  } catch (error) {
    console.error(error);
    if ($('#opening-status')) Pento.set($('#opening-status'), 'Could not load the film.', '映像を読み込めませんでした。');
    if (!status.hidden) Pento.set(status, 'The town could not be loaded. Please try again later.', 'まちをよみこめませんでした。またあとでためしてね。');
    if (!episodeStatus.hidden) Pento.set(episodeStatus, 'Could not load the episodes.', 'エピソードを読み込めませんでした。');
  }
}

loadTown();
