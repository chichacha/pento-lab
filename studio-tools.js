// Shared file destination and artwork preview for the two Pento studios.
// The directory handle is intentionally kept in this tab; no access is retained.
// A project owns one portable filename stem and a separate image sequence counter.
export function safeProjectName(value, fallback = 'project') {
  let name = Array.from(String(value ?? '').trim().normalize('NFC').replace(/[\\/:*?"<>|\x00-\x1f\x7f]/g, '_')).slice(0, 60).join('').replace(/[. ]+$/, '');
  if (!name || name === '.' || name === '..') name = fallback;
  if (/^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)/i.test(name)) name = '_' + name;
  return name;
}
export function validStep(value) {
  const n = Number(value);
  return Number.isSafeInteger(n) && n >= 1 ? Math.min(n, 999999) : 1;
}
export function imageStem(name, step) {
  return name + '_' + String(validStep(step)).padStart(3, '0');
}
export function readProjectIdentity(data, fallback) {
  // Older saved projects used the filename itself as their name, e.g. fig_007.
  if (typeof data?.projectName === 'string' || data?.nextStep != null) {
    return {projectName:safeProjectName(data.projectName ?? data.name, fallback), nextStep:validStep(data.nextStep)};
  }
  const legacy = typeof data?.name === 'string' ? data.name : '';
  const match = legacy.match(/^(.+?)[_-](\d{3,6})$/);
  return {projectName:safeProjectName(match ? match[1] : legacy, fallback), nextStep:match ? validStep(match[2]) : 1};
}
export function projectNaming(fallback) {
  const name = document.getElementById('name'), step = document.getElementById('stepNumber');
  const next = document.getElementById('nextImage');
  let changed = () => {}, live = () => {};
  const projectName = () => safeProjectName(name.value, fallback);
  const nextStep = () => validStep(step.value);
  const pngStem = () => imageStem(projectName(), nextStep());
  function update() { next.textContent = pngStem() + '.png'; live(); }
  function normalize() { name.value = projectName(); step.value = String(nextStep()); update(); }
  name.addEventListener('input', update);
  step.addEventListener('input', update);
  for (const el of [name,step]) el.addEventListener('change', () => { normalize(); changed(); });
  function restore(data) {
    const saved = readProjectIdentity(data, fallback);
    name.value = saved.projectName; step.value = String(saved.nextStep); update();
  }
  update();
  return {
    projectName, nextStep, pngStem, restore,
    state:() => ({name:projectName(), projectName:projectName(), nextStep:nextStep()}),
    advance() { step.value = String(validStep(nextStep() + 1)); update(); },
    bind(onChange,onLive) { changed = onChange; live = onLive; update(); },
    setBusy(value) { name.disabled = step.disabled = value; }
  };
}

export function studioFiles(say, projectName) {
  const $ = id => document.getElementById(id);
  let folder = null, busy = false, lastProjectFolder = null, lastProjectName = null;
  const picker = typeof window.showDirectoryPicker === 'function';
  function update() {
    $('bFolder').disabled = !picker || busy;
    $('bDownloads').disabled = busy;
    $('bDownloads').hidden = !folder;
    const label = $('saveDestination');
    if (folder) {
      const name = projectName();
      const path = folder.name === name ? name : folder.name + '/' + name;
      Pento.set(label, 'Project folder: ' + path, '作品フォルダ：' + path);
    } else if (picker) Pento.set(label, 'Browser downloads · choose location to create a project folder', 'ブラウザのダウンロード · 保存先を選ぶと作品フォルダを作成します');
    else Pento.set(label, 'Browser downloads · folder selection unavailable', 'ブラウザのダウンロード（フォルダ選択非対応）');
  }
  $('bFolder').onclick = async () => {
    try {
      folder = await window.showDirectoryPicker({mode:'readwrite', id:'pento-lab-projects', startIn:'downloads'});
      lastProjectFolder = lastProjectName = null;
      update();
    } catch (e) {
      if (e.name !== 'AbortError') say('Could not select folder: ' + e.message, 'フォルダを選択できませんでした：' + Pento.error(e));
    }
  };
  $('bDownloads').onclick = () => { folder = lastProjectFolder = lastProjectName = null; update(); };
  update();
  async function save(name, blob, project = projectName()) {
    const parent = folder;
    if (parent) {
      const permission = await parent.queryPermission({mode:'readwrite'});
      if (permission !== 'granted') throw new Error(Pento.t('Folder access expired. Select the folder again.', 'フォルダへのアクセスが失効しました。もう一度選択してください。'));
      // Reuse a directly selected project folder instead of creating name/name.
      const destination = parent.name === project ? parent : await parent.getDirectoryHandle(project, {create:true});
      lastProjectFolder = destination; lastProjectName = project;
      let handle;
      try { handle = await destination.getFileHandle(name); }
      catch (e) { if (e.name !== 'NotFoundError') throw e; }
      if (handle && !confirm(Pento.t('Replace ' + name + ' in ' + destination.name + '?', destination.name + ' 内の ' + name + ' を上書きしますか？'))) {
        say('Save cancelled.', '保存を中止しました。');
        return false;
      }
      if (!handle) handle = await destination.getFileHandle(name, {create:true});
      const writable = await handle.createWritable();
      try { await writable.write(blob); await writable.close(); }
      catch (e) { try { await writable.abort(); } catch {} throw e; }
      return true;
    }
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    return true;
  }
  async function open(readProject) {
    if (!folder || typeof window.showOpenFilePicker !== 'function') {
      $('file').click();
      return;
    }
    try {
      const [handle] = await window.showOpenFilePicker({
        startIn:lastProjectName === projectName() && lastProjectFolder ? lastProjectFolder : folder, id:'pento-lab-open', multiple:false,
        types:[{description:'Pento Lab JSON',accept:{'application/json':['.json']}}]
      });
      await readProject(await (await handle.getFile()).text());
    } catch (e) {
      if (e.name !== 'AbortError') say('Could not open: ' + e.message, '開けませんでした：' + Pento.error(e));
    }
  }
  return {save, open, refresh:update, setBusy(value) { busy = value; update(); }};
}

// Each studio stores its autosaved workspace in localStorage.
// Sweep only that studio's own key, leaving exported files and preferences alone.
export function bindWorkspaceReset(storageKey, say, ready = () => true) {
  const button = document.getElementById('bSweep');
  button.onclick = () => {
    if (!ready()) return;
    const prompt = Pento.t(
      'Sweep this workspace and start over? This clears the saved workspace, including your pieces, project name, steps and style. Your exported files and language preference will not change. Save the project first if you want to keep it.',
      '制作室をお掃除して、最初からやり直しますか？ピース、作品名、手順、スタイルなど、この制作室に記憶された作業内容が消去されます。保存済みのファイルと言語設定は変わりません。残したい場合は先に作品データを保存してください。'
    );
    if (!confirm(prompt)) return;
    try {
      localStorage.removeItem(storageKey);
      window.location.reload();
    } catch (e) {
      say('Could not reset the workspace: ' + e.message, '作業画面を初期化できませんでした：' + Pento.error(e));
    }
  };
}

// A consistent hatch/unhatch interaction for the private example collections.
export function bindExampleEgg(onHatch = () => {}) {
  const button = document.getElementById('bEgg'), examples = document.getElementById('examples');
  function toggle() {
    const hidden = examples.hidden = !examples.hidden;
    button.setAttribute('aria-expanded', String(!hidden));
    button.querySelector('span').textContent = hidden ? '🥚' : '🐣';
    const en = hidden ? 'Hatch the egg' : 'Close examples';
    const ja = hidden ? 'たまごを割ってみよう' : '作例を閉じる';
    Pento.set(button, en, ja, 'title');
    Pento.set(button, en, ja, 'aria-label');
    if (!hidden) onHatch();
  }
  button.onclick = toggle;
  return toggle;
}

// Preview uses the same capture function and framing as PNG output, at a smaller
// resolution. It never changes the editor, selection or recorded animation.
export function artworkPreview(capture, ready = () => true) {
  const $ = id => document.getElementById(id);
  const panel = $('artworkPreview'), image = $('artworkImage'), status = $('artworkStatus');
  const editor = $('bEditView'), artwork = $('bArtworkView');
  let active = false, queued = false, capturing = false, revision = 0, url = null;
  function clearImage() {
    image.removeAttribute('src');
    image.hidden = true;
    if (url) URL.revokeObjectURL(url);
    url = null;
  }
  function setActive(next) {
    active = next;
    revision++;
    panel.hidden = !active;
    editor.setAttribute('aria-pressed', String(!active));
    artwork.setAttribute('aria-pressed', String(active));
    const canvas = $('stage').querySelector('canvas');
    if (canvas) { canvas.style.visibility = active ? 'hidden' : ''; canvas.inert = active; }
    if (!active) clearImage();
    else {
      status.hidden = false;
      Pento.set(status, 'Preparing preview…', 'プレビューを準備中…');
      refresh();
    }
  }
  function refresh() {
    if (!active || capturing || queued || !ready()) return;
    queued = true;
    requestAnimationFrame(async () => {
      queued = false;
      if (!active || !ready()) return;
      const rev = ++revision;
      try {
        // Suppress refresh calls made by the capture's own editor restoration.
        capturing = true;
        const pending = capture(1000);
        capturing = false;
        const blob = await pending;
        if (!active || rev !== revision) return;
        const nextUrl = URL.createObjectURL(blob);
        clearImage();
        url = nextUrl;
        image.src = url;
        image.hidden = false;
        status.hidden = true;
      } catch (e) {
        if (active && rev === revision) {
          clearImage();
          status.hidden = false;
          Pento.set(status, 'Preview unavailable: ' + e.message, 'プレビューできませんでした：' + Pento.error(e));
        }
      } finally { capturing = false; }
    });
  }
  editor.onclick = () => setActive(false);
  artwork.onclick = () => setActive(true);
  $('pool').addEventListener('pointerdown', () => { if (active) setActive(false); }, true);
  $('pool').addEventListener('keydown', () => { if (active) setActive(false); }, true);
  return {refresh, show:() => setActive(true), edit:() => setActive(false)};
}
