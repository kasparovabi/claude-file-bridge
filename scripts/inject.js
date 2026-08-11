window.__fileBridge = {
  base: 'http://127.0.0.1:8765',

  pickInput(accept) {
    const all = [...document.querySelectorAll('input[type=file]')];
    if (!accept) return all[0];
    return all.filter(i => (i.accept || '').includes(accept))[0] || all[0];
  },

  async attach(filename, opts) {
    opts = opts || {};
    const input = opts.input || this.pickInput(opts.accept);
    if (!input) return { ok: false, err: 'no file input on page' };

    let blob;
    try {
      const resp = await fetch(this.base + '/' + filename, { mode: 'cors' });
      if (!resp.ok) return { ok: false, err: 'server returned ' + resp.status };
      blob = await resp.blob();
    } catch (e) {
      return { ok: false, err: String(e) + ' (check Access-Control-Allow-Private-Network)' };
    }

    const file = new File([blob], filename, {
      type: opts.type || blob.type || 'application/octet-stream',
      lastModified: Date.now()
    });
    const dt = new DataTransfer();
    dt.items.add(file);
    input.files = dt.files;
    input.dispatchEvent(new Event('change', { bubbles: true }));
    return { ok: true, size: file.size, type: file.type };
  },

  start(filename, opts) {
    window.__fileBridgeResult = null;
    this.attach(filename, opts).then(r => { window.__fileBridgeResult = r; });
    return 'started, read window.__fileBridgeResult';
  },

  async confirm(labels, waitMs) {
    labels = labels || ['Save', 'Confirm', 'Apply', 'Done'];
    await new Promise(r => setTimeout(r, waitMs || 3000));
    const scope = document.querySelector('[role=dialog]') || document;
    const btn = [...scope.querySelectorAll('button')]
      .find(b => labels.some(l => b.innerText.trim().toLowerCase() === l.toLowerCase()));
    if (!btn) return { ok: false, err: 'no button matching ' + labels.join(', ') };
    btn.click();
    await new Promise(r => setTimeout(r, 4000));
    return { ok: true, dialogStillOpen: !!document.querySelector('[role=dialog]') };
  }
};
'file bridge ready';
