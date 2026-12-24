// Shared file destination and artwork preview for the two Pento studios.
// The directory handle is intentionally kept in this tab; no access is retained.
export function studioFiles(say) {
  const $ = id => document.getElementById(id);
  let folder = null, busy = false;
  const picker = typeof window.showDirectoryPicker === 'function';
  function update() {
    $('bFolder').disabled = !picker || busy;
    $('bDownloads').disabled = busy;
    $('bDownloads').hidden = !folder;
    const label = $('saveDestination');
    if (folder) Pento.set(label, 'Folder: ' + folder.name, '保存先：' + folder.name);
    else if (picker) Pento.set(label, 'Browser downloads', 'ブラウザのダウンロード');
    else Pento.set(label, 'Browser downloads · folder selection unavailable', 'ブラウザのダウンロード（フォルダ選択非対応）');
  }
  $('bFolder').onclick = async () => {
    try {
      folder = await window.showDirectoryPicker({mode:'readwrite', id:'pento-lab-projects'});
      update();
    } catch (e) {
      if (e.name !== 'AbortError') say('Could not select folder: ' + e.message, 'フォルダを選択できませんでした：' + Pento.error(e));
    }
  };
  $('bDownloads').onclick = () => { folder = null; update(); };
  update();
  async function save(name, blob) {
    const destination = folder;
    if (destination) {
      const permission = await destination.queryPermission({mode:'readwrite'});
      if (permission !== 'granted') throw new Error(Pento.t('Folder access expired. Select the folder again.', 'フォルダへのアクセスが失効しました。もう一度選択してください。'));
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
        startIn:folder, id:'pento-lab-open', multiple:false,
        types:[{description:'Pento Lab JSON',accept:{'application/json':['.json']}}]
      });
      await readProject(await (await handle.getFile()).text());
    } catch (e) {
      if (e.name !== 'AbortError') say('Could not open: ' + e.message, '開けませんでした：' + Pento.error(e));
    }
  }
  return {save, open, setBusy(value) { busy = value; update(); }};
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
