// Generates a clean, Lab4Net-branded, unindexed 1-click download dashboard at index.html
// for every active media folder in yasukeblk/lab4net-media. Zero dependencies (Node 22+).
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const BASE_URL = 'https://yasukeblk.github.io/lab4net-media';
const REPO_URL = 'https://github.com/yasukeblk/lab4net-media';
const IGNORE_DIRS = new Set(['.git', '.github', 'scripts', 'studio', 'node_modules']);

function fmtSize(bytes) {
  if (bytes >= 1e6) return (bytes / 1e6).toFixed(1) + ' MB';
  if (bytes >= 1e3) return Math.round(bytes / 1e3) + ' KB';
  return bytes + ' B';
}

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function classify(name) {
  const n = name.toLowerCase();
  if (n.endsWith('.mp4')) {
    if (n.includes('short') || n.includes('vertical')) return { role: 'Short / Reel (9:16)', badge: 'short', order: 2 };
    return { role: 'Full Video (16:9)', badge: 'video', order: 1 };
  }
  if (n.endsWith('.srt')) return { role: 'Captions (.srt)', badge: 'srt', order: 3 };
  if (n.endsWith('.png') || n.endsWith('.jpg') || n.endsWith('.webp')) {
    const qcm = /quiz_(\d+)_/i.exec(n);
    if (qcm) return { role: `Quiz Card #${qcm[1]} (4:5)`, badge: 'img', order: 4 };
    if (n.includes('thumb_b')) return { role: 'Thumb B (A/B Test)', badge: 'img', order: 5 };
    if (n.includes('cover') || n.includes('vertical')) return { role: 'Vertical Cover (9:16)', badge: 'img', order: 6 };
    return { role: 'Thumb A (Primary)', badge: 'img', order: 4 };
  }
  if (n.endsWith('.ics')) return { role: 'Calendar (.ics)', badge: 'cal', order: 7 };
  return { role: 'Asset', badge: 'other', order: 9 };
}

function prettyFolder(name) {
  if (name === 'promo') return 'Lab4Net Promo Ad Pack';
  const lm = /^lesson-(\d+)$/i.exec(name);
  if (lm) return `CCNA Lesson ${Number(lm[1])}`;
  const bm = /^breakout-(\d+)$/i.exec(name);
  if (bm) return `Sunday Browse Breakout #${Number(bm[1])}`;
  const qbm = /^quiz-bank-(\d+)$/i.exec(name);
  if (qbm) return `CCNA Social Quiz Bank #${Number(qbm[1])}`;
  const qm = /^quiz-(\d+)$/i.exec(name);
  if (qm) return `CCNA Social Quiz #${Number(qm[1])}`;
  return name;
}

const dirs = fs.readdirSync(ROOT, { withFileTypes: true })
  .filter(d => d.isDirectory() && !IGNORE_DIRS.has(d.name) && !d.name.startsWith('.'))
  .map(d => d.name)
  .sort((a, b) => {
    // Active episodes first (newest first), promo last
    if (a === 'promo' && b !== 'promo') return 1;
    if (b === 'promo' && a !== 'promo') return -1;
    return b.localeCompare(a, undefined, { numeric: true });
  });

let totalBytes = 0;
let totalFiles = 0;

const sections = dirs.map(dir => {
  const fullDir = path.join(ROOT, dir);
  const files = fs.readdirSync(fullDir, { withFileTypes: true })
    .filter(f => f.isFile() && !f.name.startsWith('.'))
    .map(f => {
      const st = fs.statSync(path.join(fullDir, f.name));
      const meta = classify(f.name);
      return { name: f.name, size: st.size, rel: `${dir}/${f.name}`, url: `${BASE_URL}/${dir}/${f.name}`, ...meta };
    })
    .sort((a, b) => a.order - b.order || a.name.localeCompare(b.name));

  const dirBytes = files.reduce((s, f) => s + f.size, 0);
  totalBytes += dirBytes;
  totalFiles += files.length;

  const imgs = files.filter(f => f.badge === 'img');
  const thumbsHtml = imgs.length ? `<div class="thumbs">${imgs.map(img => `
    <a class="thumb" href="${esc(img.rel)}" target="_blank" rel="noopener">
      <img src="${esc(img.rel)}" alt="${esc(img.role)}" loading="lazy">
      <span>${esc(img.role)}</span>
    </a>`).join('')}</div>` : '';

  const rowsHtml = files.map(f => `
    <tr>
      <td><span class="pill pill--${f.badge}">${esc(f.role)}</span></td>
      <td class="mono fname">${esc(f.name)}</td>
      <td class="num">${esc(fmtSize(f.size))}</td>
      <td class="acts">
        <a class="btn btn--primary" href="${esc(f.rel)}" download="${esc(f.name)}">Download</a>
        <a class="btn" href="${esc(f.rel)}" target="_blank" rel="noopener">Open</a>
        <button class="btn" type="button" data-copy="${esc(f.url)}">Copy URL</button>
      </td>
    </tr>`).join('');

  const fileListJson = esc(JSON.stringify(files.map(f => ({ rel: f.rel, name: f.name }))));

  return `
  <section class="card">
    <div class="card__head">
      <div>
        <h2>${esc(prettyFolder(dir))}</h2>
        <div class="meta"><span class="mono">${esc(dir)}/</span> · ${files.length} files · ${esc(fmtSize(dirBytes))}</div>
      </div>
      <div class="head__acts">
        <button class="btn btn--ok" type="button" data-dl-all="${fileListJson}">⬇ Download All (${files.length})</button>
      </div>
    </div>
    ${thumbsHtml}
    <div class="table-wrap">
      <table>
        <thead><tr><th>Type</th><th>File</th><th>Size</th><th>Actions</th></tr></thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    </div>
  </section>`;
}).join('\n');

const emptyHtml = `<div class="card"><p style="color:#A3A6AD">No active media folders right now. When a new Lab4Net lesson or Sunday Breakout is published here, it will appear automatically.</p></div>`;
const updatedIso = new Date().toISOString().replace('T', ' ').slice(0, 16) + ' UTC';

const html = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Lab4Net Media Pack Downloads</title>
<style>
  :root{--bg:#0D0E10;--sf:#13151A;--bd:#262932;--tx:#EDEEF0;--tx2:#9BA2B0;--ac:#2F6BEB;--ac2:#6C9BFF;--ok:#45C08A;--warn:#E3AC45;--bad:#F2707A;}
  *{box-sizing:border-box;margin:0;padding:0}
  body{background:var(--bg);color:var(--tx);font:400 15px/1.5 Inter,system-ui,-apple-system,Segoe UI,sans-serif;-webkit-font-smoothing:antialiased;padding:32px 20px 64px}
  .wrap{max-width:1080px;margin:0 auto;display:flex;flex-direction:column;gap:24px}
  .top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;padding-bottom:18px;border-bottom:1px solid var(--bd)}
  .brand{display:flex;align-items:center;gap:12px}
  .brand h1{font-size:22px;font-weight:800;letter-spacing:-.02em}
  .brand p{font-size:13px;color:var(--tx2)}
  .top__acts{display:flex;gap:10px;flex-wrap:wrap}
  .card{background:var(--sf);border:1px solid var(--bd);border-radius:14px;padding:20px 22px;display:flex;flex-direction:column;gap:18px}
  .card__head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:12px}
  .card__head h2{font-size:19px;font-weight:700;letter-spacing:-.01em}
  .meta{font-size:13px;color:var(--tx2);margin-top:2px}
  .mono{font-family:ui-monospace,SFMono-Regular,Consolas,Menlo,monospace}
  .thumbs{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
  .thumb{display:flex;flex-direction:column;gap:6px;text-decoration:none;color:var(--tx2);font-size:12px;font-weight:600;background:#0B0C0F;border:1px solid var(--bd);border-radius:10px;padding:8px;transition:border-color .15s}
  .thumb:hover{border-color:var(--ac2);color:var(--tx)}
  .thumb img{width:100%;height:132px;object-fit:contain;border-radius:6px;background:#07080A}
  .table-wrap{overflow-x:auto}
  table{width:100%;border-collapse:collapse;font-size:13.5px}
  th,td{text-align:left;padding:10px 8px;border-bottom:1px solid rgba(255,255,255,.06);vertical-align:middle}
  th{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--tx2)}
  tr:last-child td{border-bottom:none}
  .fname{color:#D9DFEB;word-break:break-all}
  .num{white-space:nowrap;color:var(--tx2);font-variant-numeric:tabular-nums}
  .acts{display:flex;gap:6px;flex-wrap:wrap;white-space:nowrap}
  .pill{display:inline-block;padding:3px 9px;border-radius:999px;font-size:11.5px;font-weight:700;white-space:nowrap;border:1px solid transparent}
  .pill--video{background:rgba(47,107,235,.18);border-color:rgba(108,155,255,.45);color:#9FC0FF}
  .pill--short{background:rgba(242,112,122,.16);border-color:rgba(242,112,122,.45);color:#FFA6AE}
  .pill--srt{background:rgba(227,172,69,.16);border-color:rgba(227,172,69,.45);color:#FFD98A}
  .pill--img{background:rgba(69,192,138,.15);border-color:rgba(69,192,138,.42);color:#8CE6BE}
  .pill--cal{background:rgba(167,139,250,.16);border-color:rgba(167,139,250,.45);color:#D1BFFF}
  .pill--other{background:rgba(255,255,255,.08);color:var(--tx2)}
  .btn{display:inline-flex;align-items:center;gap:6px;padding:6px 12px;border-radius:8px;border:1px solid var(--bd);background:#1A1D24;color:var(--tx);font:600 12.5px/1.2 Inter,system-ui,sans-serif;text-decoration:none;cursor:pointer;transition:filter .15s,border-color .15s}
  .btn:hover{border-color:#4A5162;filter:brightness(1.08)}
  .btn--primary{background:var(--ac);border-color:var(--ac);color:#fff}
  .btn--ok{background:rgba(69,192,138,.18);border-color:rgba(69,192,138,.55);color:#A8F5D4;padding:8px 14px;font-size:13px}
  .btn--warn{background:rgba(227,172,69,.14);border-color:rgba(227,172,69,.45);color:#FFE09E}
  .foot{text-align:center;font-size:12.5px;color:var(--tx2);margin-top:8px}
  .toast{position:fixed;bottom:22px;right:22px;background:#191D26;border:1px solid var(--ac2);color:#fff;padding:10px 16px;border-radius:10px;font-size:13px;font-weight:600;box-shadow:0 12px 30px rgba(0,0,0,.5);opacity:0;transform:translateY(8px);transition:all .2s;pointer-events:none}
  .toast.show{opacity:1;transform:translateY(0)}
</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div class="brand">
      <svg viewBox="0 0 32 32" width="36" height="36" aria-hidden="true"><rect width="32" height="32" rx="7" fill="#2F6BEB"/><path d="M10 9v9.5a4.5 4.5 0 0 0 4.5 4.5H22" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/><circle cx="10" cy="9" r="3.25" fill="#fff"/><circle cx="22.5" cy="23" r="3.25" fill="#fff"/><circle cx="16.5" cy="23" r="2.4" fill="#fff"/></svg>
      <div>
        <h1>Lab4Net Media Pack Downloads</h1>
        <p>${dirs.length} active folder(s) · ${totalFiles} files · ${esc(fmtSize(totalBytes))} total · Updated ${esc(updatedIso)}</p>
      </div>
    </div>
    <div class="top__acts">
      <a class="btn" href="https://lab4net.com" target="_blank" rel="noopener">Lab4Net.com</a>
      <a class="btn btn--warn" href="${REPO_URL}/actions/workflows/prune-media.yml" target="_blank" rel="noopener">🧹 1-Click Prune Media</a>
    </div>
  </header>
  ${sections || emptyHtml}
  <footer class="foot">Unindexed media CDN for Lab4Net Metricool handoffs &amp; local backups · Allow multiple downloads in your browser if prompted on "Download All".</footer>
</div>
<div class="toast" id="toast"></div>
<script>
const toast = document.getElementById('toast');
let timer;
function showToast(msg) {
  toast.textContent = msg; toast.classList.add('show');
  clearTimeout(timer); timer = setTimeout(() => toast.classList.remove('show'), 2400);
}
document.addEventListener('click', (e) => {
  const cp = e.target.closest('[data-copy]');
  if (cp) {
    navigator.clipboard.writeText(cp.dataset.copy).then(() => showToast('Copied HTTPS URL!'));
    return;
  }
  const all = e.target.closest('[data-dl-all]');
  if (all) {
    const files = JSON.parse(all.dataset.dlAll);
    showToast('Starting ' + files.length + ' downloads...');
    files.forEach((f, idx) => {
      setTimeout(() => {
        const a = document.createElement('a');
        a.href = f.rel; a.download = f.name;
        document.body.appendChild(a); a.click(); a.remove();
      }, idx * 400);
    });
  }
});
</script>
</body>
</html>
`;

fs.writeFileSync(path.join(ROOT, 'index.html'), html, 'utf8');
console.log(`Built index.html: ${dirs.length} folder(s), ${totalFiles} files (${fmtSize(totalBytes)})`);
