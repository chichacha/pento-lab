// One complete Season 2 film. Add its YouTube ID in data/hint-film.json.
const player = document.getElementById('season-two-player');
const poster = document.getElementById('season-two-poster');
const play = document.getElementById('season-two-play');
const status = document.getElementById('season-two-status');
const watch = document.getElementById('season-two-watch');
const idPattern = /^[A-Za-z0-9_-]{11}$/;

Pento.set(poster, 'Pento Town friends gathered around a partly filled puzzle board', 'パズルボードに集まったペントタウンの仲間たち', 'alt');

try {
  const response = await fetch(new URL('../data/hint-film.json', import.meta.url));
  if (!response.ok) throw new Error('Season 2 film configuration not found');
  const film = await response.json();
  if (typeof film.poster === 'string' && film.poster) {
    poster.src = film.poster;
    poster.classList.toggle('hint-film-screenshot', film.posterCrop === true);
  }
  poster.addEventListener('error', () => { poster.hidden = true; }, {once:true});
  if (typeof film.youtubeId === 'string' && idPattern.test(film.youtubeId)) {
    const id = film.youtubeId;
    status.hidden = true;
    play.hidden = false;
    watch.href = 'https://www.youtube.com/watch?v=' + id;
    watch.hidden = false;
    play.addEventListener('click', () => {
      const frame = document.createElement('iframe');
      frame.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&playsinline=1&rel=0';
      Pento.set(frame, 'Pento Town · Season 2', 'ペントタウン · シーズン2', 'title');
      frame.allow = 'autoplay; encrypted-media; picture-in-picture; web-share; fullscreen';
      frame.allowFullscreen = true;
      frame.referrerPolicy = 'strict-origin-when-cross-origin';
      player.replaceChildren(frame);
      frame.focus();
    }, {once:true});
  }
} catch (error) {
  // A missing video/config must never prevent the hints from working below.
  console.warn('Season 2 is not available yet:', error);
}
