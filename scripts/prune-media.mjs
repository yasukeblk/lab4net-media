// Safe media pruner for yasukeblk/lab4net-media.
// Determines which top-level folders to prune:
//   - Explicit mode (FOLDERS="breakout-01,lesson-15"): prunes those exact folders (refusing protected dirs).
//   - Auto mode (FOLDERS="auto" or empty): checks @lab4net YouTube RSS feeds and ONLY prunes
//     lesson-<NN> / breakout-<NN> folders whose corresponding full video has been LIVE on YouTube
//     for at least MIN_AGE_DAYS (default 5 days), guaranteeing Metricool already published it and
//     you had ample time to save local backups.
//
// Outputs PRUNED_LIST to GITHUB_OUTPUT (if set) and removes the approved folders from disk.
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const CHANNEL_ID = 'UCL6wfEQulHIG-4uQJQzv-yg';
const PLAYLIST_ID = 'PLA56D_-IaDOs';
const PROTECTED = new Set(['.git', '.github', 'scripts', 'studio', 'promo', 'node_modules']);

const FOLDERS_ARG = (process.env.FOLDERS || 'auto').trim();
const MIN_AGE_DAYS = Math.max(0, Number(process.env.MIN_AGE_DAYS ?? 5));
const DRY_RUN = String(process.env.DRY_RUN || 'false').toLowerCase() === 'true';

function decodeXml(s) {
  return String(s || '')
    .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'");
}

function parseEntries(xml) {
  const out = [];
  for (const m of xml.matchAll(/<entry>([\s\S]*?)<\/entry>/g)) {
    const b = m[1];
    const id = /<yt:videoId>([^<]+)<\/yt:videoId>/.exec(b)?.[1]?.trim();
    const title = decodeXml(/<title>([\s\S]*?)<\/title>/.exec(b)?.[1]?.trim());
    const link = /<link[^>]+rel="alternate"[^>]+href="([^"]+)"/.exec(b)?.[1]?.trim() || '';
    const published = /<published>([^<]+)<\/published>/.exec(b)?.[1]?.trim() || '';
    const desc = decodeXml(/<media:description>([\s\S]*?)<\/media:description>/.exec(b)?.[1]?.trim());
    const isShort = /\/shorts\//i.test(link) || /#[a-zA-Z]/.test(title) || (/related video/i.test(desc) && !/chapters:/i.test(desc));
    if (id && !isShort) out.push({ id, title, published, desc });
  }
  return out;
}

async function fetchFeed(url) {
  const res = await fetch(url, { headers: { 'user-agent': 'Lab4Net-Media-Pruner/1.0' } });
  if (!res.ok) throw new Error(`HTTP ${res.status} fetching ${url}`);
  return res.text();
}

function listCandidateDirs() {
  return fs.readdirSync(ROOT, { withFileTypes: true })
    .filter(d => d.isDirectory() && !PROTECTED.has(d.name) && !d.name.startsWith('.'))
    .map(d => d.name)
    .sort();
}

function matchesFolder(dir, entry) {
  // 1. Check lesson number match ("Lesson 12:" or "(CCNA #12)")
  const lm = /^lesson-(\d+)$/i.exec(dir);
  if (lm) {
    const num = Number(lm[1]);
    if (new RegExp(`(?:CCNA\\s+Lesson\\s+${num}\\b|CCNA\\s*#${num}\\b)`, 'i').test(entry.title)) return true;
  }
  // 2. Check slug keywords from the folder's full MP4 filename against YouTube description lab4net.com/#/labs/<slug>
  const slugMatch = /lab4net\.com\/#\/labs\/([a-z0-9-]+)/i.exec(entry.desc);
  if (slugMatch) {
    const ytTokens = slugMatch[1].split('-').filter(w => w.length >= 4 && !['incident', 'with', 'from', 'that'].includes(w));
    const files = fs.readdirSync(path.join(ROOT, dir)).join(' ').toLowerCase();
    const hits = ytTokens.filter(t => files.includes(t));
    if (ytTokens.length >= 2 && hits.length >= Math.min(2, ytTokens.length)) return true;
  }
  return false;
}

function setOutput(key, val) {
  if (process.env.GITHUB_OUTPUT) {
    fs.appendFileSync(process.env.GITHUB_OUTPUT, `${key}=${val}\n`);
  }
}

async function main() {
  const existing = listCandidateDirs();
  let toPrune = [];

  if (FOLDERS_ARG.toLowerCase() !== 'auto' && FOLDERS_ARG !== '') {
    const requested = FOLDERS_ARG.split(',').map(s => s.trim().replace(/^\/|\/$/g, '')).filter(Boolean);
    for (const f of requested) {
      if (PROTECTED.has(f) || f.includes('..') || f.includes('/')) {
        throw new Error(`Refusing to prune protected or invalid folder: ${f}`);
      }
      if (fs.existsSync(path.join(ROOT, f)) && fs.statSync(path.join(ROOT, f)).isDirectory()) {
        toPrune.push({ dir: f, reason: 'explicitly requested' });
      } else {
        console.log(`Skipping "${f}" (folder does not exist).`);
      }
    }
  } else {
    const [plXml, chXml] = await Promise.all([
      fetchFeed(`https://www.youtube.com/feeds/videos.xml?playlist_id=${PLAYLIST_ID}`),
      fetchFeed(`https://www.youtube.com/feeds/videos.xml?channel_id=${CHANNEL_ID}`),
    ]);
    const liveVideos = [...parseEntries(plXml), ...parseEntries(chXml)];
    const nowMs = Date.now();
    const minAgeMs = MIN_AGE_DAYS * 86400 * 1000;

    for (const dir of existing) {
      if (!/^(lesson|breakout)-\d+$/i.test(dir)) {
        console.log(`Keeping "${dir}/" (non-auto folder).`);
        continue;
      }
      const match = liveVideos.find(v => matchesFolder(dir, v));
      if (!match) {
        console.log(`Keeping "${dir}/" (not yet confirmed published on YouTube).`);
        continue;
      }
      const pubMs = Date.parse(match.published);
      const ageDays = ((nowMs - pubMs) / 86400000).toFixed(1);
      if (Number.isNaN(pubMs) || nowMs - pubMs < minAgeMs) {
        console.log(`Keeping "${dir}/" (live on YouTube as "${match.title}", only ${ageDays}d old < ${MIN_AGE_DAYS}d safety buffer).`);
        continue;
      }
      toPrune.push({ dir, reason: `live on YouTube ${ageDays}d ago (${match.id}: ${match.title})` });
    }
  }

  if (!toPrune.length) {
    console.log('Nothing to prune.');
    setOutput('pruned', '');
    return;
  }

  for (const item of toPrune) {
    console.log(`${DRY_RUN ? '[DRY RUN] Would prune' : 'Pruning'} ${item.dir}/ — ${item.reason}`);
    if (!DRY_RUN) {
      fs.rmSync(path.join(ROOT, item.dir), { recursive: true, force: true });
    }
  }

  setOutput('pruned', DRY_RUN ? '' : toPrune.map(x => x.dir).join(', '));
}

main().catch(err => {
  console.error(err);
  process.exit(1);
});
