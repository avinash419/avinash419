const state = {
  currentUrl: null,
  history: [],
};

const previewEl = document.getElementById('preview');
const fileInput = document.getElementById('file-input');
const uploadBtn = document.getElementById('upload-btn');

function pushHistory(url) {
  if (url) state.history.push(url);
}

function setPreview(url) {
  state.currentUrl = url;
  previewEl.src = url;
}

uploadBtn?.addEventListener('click', async () => {
  const file = fileInput?.files?.[0];
  if (!file) return alert('Choose a file first');
  const form = new FormData();
  form.append('file', file);
  const res = await fetch('/api/upload', { method: 'POST', body: form });
  const data = await res.json();
  pushHistory(data.url);
  setPreview(data.url);
});

document.querySelector('.toolbar')?.addEventListener('click', async (e) => {
  const target = e.target;
  if (!(target instanceof HTMLElement)) return;
  const action = target.dataset.action;
  if (!action) return;
  if (!state.currentUrl) return alert('Upload an image first');

  const res = await fetch(`/api/${action}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: state.currentUrl })
  });
  const data = await res.json();
  if (data.error) return alert(data.error);
  pushHistory(data.url);
  setPreview(data.url);
});

document.getElementById('download-btn')?.addEventListener('click', async () => {
  if (!state.currentUrl) return alert('Upload an image first');
  const format = document.getElementById('format').value;
  const res = await fetch('/api/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: state.currentUrl, format })
  });
  const data = await res.json();
  if (data.url) window.location.href = data.url;
});

document.getElementById('share-link')?.addEventListener('click', async () => {
  if (!state.currentUrl) return alert('Upload an image first');
  const res = await fetch('/api/share', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ url: state.currentUrl }) });
  const data = await res.json();
  if (data.url) {
    navigator.clipboard?.writeText(window.location.origin + data.url).catch(() => {});
    alert('Shareable link copied to clipboard');
  }
});

document.getElementById('preset')?.addEventListener('change', async (e) => {
  const value = e.target.value;
  if (!state.currentUrl) return;
  const res = await fetch('/api/preset', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ preset: value })
  });
  const data = await res.json();
  for (const step of data.actions || []) {
    const res = await fetch(`/api/${step.action}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: state.currentUrl, ...step })
    });
    const out = await res.json();
    if (out.error) break;
    pushHistory(out.url);
    setPreview(out.url);
  }
});

