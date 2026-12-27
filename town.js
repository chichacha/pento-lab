// Render the gallery from town.json using Pento Lab's shared language switch.
const gallery = document.querySelector('#town-gallery');
const status = document.querySelector('#town-status');
const dialog = document.querySelector('#town-dialog');
const dialogTitle = document.querySelector('#town-dialog-title');
const dialogImage = document.querySelector('#town-dialog-image');
const dialogCaption = document.querySelector('#town-dialog-caption');
const fullImage = document.querySelector('#town-full-image');
const localize = (element, copy, attr = null) => Pento.set(element, copy.en, copy.ja, attr);

function openImage(entry) {
  localize(dialogTitle, entry.title);
  localize(dialogCaption, entry.caption);
  localize(dialogImage, entry.alt, 'alt');
  dialogImage.src = entry.image;
  fullImage.href = entry.image;
  if (typeof dialog.showModal === 'function') {
    dialog.showModal();
  } else {
    // Older browsers can still view the original image.
    location.href = entry.image;
  }
}

document.querySelector('#town-close').addEventListener('click', () => dialog.close());
dialog.addEventListener('click', event => {
  if (event.target === dialog) {
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  }
});

function element(tag, className) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  return el;
}

function renderEntry(entry, index) {
  const figure = element('figure', 'town-card');
  figure.id = entry.id;
  const button = element('button', 'town-image-button');
  button.type = 'button';
  Pento.set(button, 'View larger: ' + entry.title.en, entry.title.ja + 'をおおきくみる', 'aria-label');
  const img = element('img');
  localize(img, entry.alt, 'alt');
  img.width = entry.width;
  img.height = entry.height;
  img.loading = index === 0 ? 'eager' : 'lazy';
  img.decoding = 'async';
  if (index === 0) img.fetchPriority = 'high';
  const label = element('span', 'town-view-label');
  Pento.set(label, 'View larger', 'おおきくみる');
  button.append(img, label);
  button.addEventListener('click', () => openImage(entry));
  img.addEventListener('error', () => {
    const message = element('div', 'town-image-error');
    Pento.set(message, 'This image could not be loaded.', 'えをよみこめませんでした。');
    button.replaceWith(message);
  }, { once: true });
  img.src = entry.image;

  const caption = element('figcaption');
  const heading = element('div', 'town-caption-heading');
  const title = element('h2');
  localize(title, entry.title);
  const date = element('time');
  date.dateTime = entry.date;
  const timestamp = new Date(entry.date + 'T00:00:00Z');
  const format = locale => new Intl.DateTimeFormat(locale, {
    year: 'numeric', month: 'long', timeZone: 'UTC'
  }).format(timestamp);
  Pento.set(date, format('en'), format('ja'));
  heading.append(title, date);
  const description = element('p');
  localize(description, entry.caption);
  caption.append(heading, description);
  figure.append(button, caption);
  return figure;
}

async function loadTown() {
  try {
    const response = await fetch('data/town.json');
    if (!response.ok) throw new Error('Could not load town.json');
    const { entries } = await response.json();
    if (!Array.isArray(entries)) throw new Error('Invalid gallery');
    if (!entries.length) {
      Pento.set(status, 'The town is still taking shape. Come back soon!', 'まだまちづくりのとちゅうだよ。またみにきてね！');
      return;
    }
    // Build the cards before attaching them; no partial gallery on malformed data.
    gallery.replaceChildren(...entries.map(renderEntry));
    status.hidden = true;
  } catch (error) {
    console.error(error);
    Pento.set(status, 'The town could not be loaded. Please try again later.', 'まちをよみこめませんでした。またあとでためしてね。');
  }
}

loadTown();
