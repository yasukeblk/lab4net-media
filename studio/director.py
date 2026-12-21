"""Live Browser Director for Lab4Net Studio v3 (Phase 1).

Injects all recording polish cleanly at runtime (zero modifications to Lab4Net
production source code or CI snapshots):
- Lawrence Systems-style transform-invariant vector zoom/pan camera (`__l4nCam`)
- Live IOS Console Line Highlighter (`__l4nHighlightCLI`) + readable 2x CLI Proof
  Card (`__l4nProofCard`) so viewers immediately see smoking-gun `show` lines
- Dynamic 9:16 Shorts Framing (`split` / `map` / `console`) inside the iPhone
  Dynamic Island-safe layout so topology packets and CLI lines are huge & crystal
  clear on phones
- Exact ElevenLabs word-timestamped kinetic Shorts captions (`__l4nStartCaptions`)
- Automatic SFX timestamp logging (`LiveRecorder`) synced to real typing, zooms,
  callouts, and highlights!
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from .audio_master import SfxEvent

# ---------------------------------------------------------------------------
# 16:9 Long-Form Overlay CSS + Runtime Director JS
# ---------------------------------------------------------------------------

LONGFORM_DIRECTOR_CSS = """
html, body { overflow: hidden !important; }
#app {
  transform-origin: 0 0;
  transition: transform 0.72s cubic-bezier(0.22, 1, 0.36, 1);
  will-change: transform;
}
#__l4n_curtain {
  position: fixed; inset: 0; background: #000000; z-index: 2147483647;
  pointer-events: none; display: none;
}
#__l4n_chapter {
  position: fixed; top: 18px; right: 20px; z-index: 999990;
  pointer-events: none;
  display: inline-flex; align-items: center; gap: 9px;
  padding: 8px 16px; border-radius: 999px;
  background: rgba(13, 14, 16, 0.90);
  border: 1px solid rgba(108, 155, 255, 0.48);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.50);
  backdrop-filter: blur(10px);
  color: #D4DFF6; font-family: 'Inter', system-ui, sans-serif;
  font-size: 13px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase;
  opacity: 0; transform: translateY(-6px);
  transition: opacity 0.28s ease, transform 0.28s ease;
}
#__l4n_chapter.show { opacity: 1; transform: translateY(0); }
#__l4n_chapter .dot {
  width: 8px; height: 8px; border-radius: 50%; background: #6C9BFF;
  box-shadow: 0 0 10px #6C9BFF;
}
#__l4n_callout {
  position: fixed; bottom: 26px; right: 24px; z-index: 999991;
  pointer-events: none; max-width: 520px;
  padding: 15px 20px; border-radius: 14px;
  background: rgba(17, 19, 24, 0.95);
  border: 1.5px solid rgba(108, 155, 255, 0.62);
  box-shadow: 0 16px 38px rgba(0, 0, 0, 0.62), 0 0 24px rgba(47, 107, 235, 0.22);
  backdrop-filter: blur(12px);
  font-family: 'Inter', system-ui, sans-serif;
  opacity: 0; transform: translateY(12px) scale(0.97);
  transition: opacity 0.28s ease, transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}
#__l4n_callout.show { opacity: 1; transform: translateY(0) scale(1); }
#__l4n_callout.warn { border-color: rgba(227, 172, 69, 0.72); box-shadow: 0 16px 38px rgba(0,0,0,0.62), 0 0 24px rgba(227,172,69,0.20); }
#__l4n_callout.bad  { border-color: rgba(242, 112, 122, 0.75); box-shadow: 0 16px 38px rgba(0,0,0,0.62), 0 0 24px rgba(242,112,122,0.22); }
#__l4n_callout.ok   { border-color: rgba(69, 192, 138, 0.75); box-shadow: 0 16px 38px rgba(0,0,0,0.62), 0 0 24px rgba(69,192,138,0.24); }
#__l4n_callout .ck {
  font-size: 11px; font-weight: 800; letter-spacing: 0.09em; text-transform: uppercase;
  color: #6C9BFF; margin-bottom: 5px;
}
#__l4n_callout.warn .ck { color: #F5C35A; }
#__l4n_callout.bad  .ck { color: #FF838C; }
#__l4n_callout.ok   .ck { color: #4FD89C; }
#__l4n_callout .ct { font-size: 16px; line-height: 1.42; color: #F1F3F6; font-weight: 500; }
#__l4n_callout code {
  font-family: 'JetBrains Mono', monospace; font-size: 14.5px;
  background: rgba(255,255,255,0.09); padding: 2px 6px; border-radius: 5px; color: #A6C2FF;
}

/* Live Console Line Highlighter (injected inside .con__out) */
.l4n-cli-dim { opacity: 0.42; transition: opacity 0.28s ease; }
.l4n-cli-hl {
  display: block;
  margin: 2px -8px;
  padding: 3px 8px;
  border-radius: 6px;
  border-left: 3.5px solid #6C9BFF;
  background: rgba(47, 107, 235, 0.24);
  color: #FFFFFF !important;
  font-weight: 700;
  opacity: 1 !important;
  box-shadow: 0 0 18px rgba(47, 107, 235, 0.28);
  animation: l4nHlPop 0.32s cubic-bezier(0.22, 1, 0.36, 1);
}
.l4n-cli-hl.warn { border-left-color: #F5C35A; background: rgba(227, 172, 69, 0.24); box-shadow: 0 0 18px rgba(227, 172, 69, 0.25); }
.l4n-cli-hl.bad  { border-left-color: #FF6B77; background: rgba(242, 112, 122, 0.26); box-shadow: 0 0 18px rgba(242, 112, 122, 0.28); }
.l4n-cli-hl.ok   { border-left-color: #45C08A; background: rgba(69, 192, 138, 0.24); box-shadow: 0 0 18px rgba(69, 192, 138, 0.28); }
@keyframes l4nHlPop {
  0% { transform: translateX(-6px); opacity: 0.2; }
  100% { transform: translateX(0); opacity: 1; }
}

/* 2x Readable CLI Proof Popout Card (works in both 16:9 and 9:16!) */
#__l4n_proof {
  position: fixed; left: 50%; bottom: 28px; z-index: 999993;
  transform: translateX(-50%) translateY(16px) scale(0.96);
  pointer-events: none;
  min-width: 560px; max-width: 92%;
  padding: 16px 22px; border-radius: 14px;
  background: rgba(11, 13, 18, 0.96);
  border: 2px solid rgba(108, 155, 255, 0.72);
  box-shadow: 0 22px 54px rgba(0, 0, 0, 0.75), 0 0 32px rgba(47, 107, 235, 0.25);
  opacity: 0;
  transition: opacity 0.28s ease, transform 0.32s cubic-bezier(0.22, 1, 0.36, 1);
}
#__l4n_proof.show { opacity: 1; transform: translateX(-50%) translateY(0) scale(1); }
#__l4n_proof.warn { border-color: rgba(245, 195, 90, 0.85); box-shadow: 0 22px 54px rgba(0,0,0,0.75), 0 0 32px rgba(227,172,69,0.28); }
#__l4n_proof.bad  { border-color: rgba(255, 107, 119, 0.85); box-shadow: 0 22px 54px rgba(0,0,0,0.75), 0 0 32px rgba(242,112,122,0.30); }
#__l4n_proof.ok   { border-color: rgba(69, 192, 138, 0.85); box-shadow: 0 22px 54px rgba(0,0,0,0.75), 0 0 32px rgba(69,192,138,0.30); }
#__l4n_proof .pk {
  font-family: 'Inter', system-ui, sans-serif;
  font-size: 12px; font-weight: 800; letter-spacing: 0.09em; text-transform: uppercase;
  color: #7FA8FF; margin-bottom: 8px;
}
#__l4n_proof.warn .pk { color: #F5C35A; }
#__l4n_proof.bad  .pk { color: #FF838C; }
#__l4n_proof.ok   .pk { color: #54E0A2; }
#__l4n_proof pre {
  margin: 0;
  font-family: 'JetBrains Mono', monospace;
  font-size: 20px; line-height: 1.45; font-weight: 600;
  color: #F4F6FA; white-space: pre-wrap;
}

/* Screen-Studio-style Animated Cursor & Click Ripple */
#__l4n_cursor {
  position: fixed; left: 0; top: 0; z-index: 999998;
  width: 30px; height: 30px; pointer-events: none;
  opacity: 0;
  transform: translate3d(-80px, -80px, 0) scale(1);
  transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.22s ease;
  filter: drop-shadow(0 4px 10px rgba(0, 0, 0, 0.65));
}
#__l4n_cursor.show { opacity: 1; }
#__l4n_cursor.clicking { transform: var(--cur-pos, translate3d(0,0,0)) scale(0.84) !important; transition-duration: 0.09s; }
#__l4n_ripple {
  position: fixed; left: 0; top: 0; z-index: 999997;
  width: 44px; height: 44px; margin-left: -22px; margin-top: -22px;
  border-radius: 50%; pointer-events: none;
  border: 2.5px solid #6C9BFF;
  background: rgba(108, 155, 255, 0.22);
  opacity: 0; transform: scale(0.25);
}
#__l4n_ripple.pulse {
  animation: l4nRipple 0.48s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
#__l4n_ripple.ok { border-color: #45C08A; background: rgba(69, 192, 138, 0.24); }
@keyframes l4nRipple {
  0%   { opacity: 0.95; transform: scale(0.25); }
  100% { opacity: 0; transform: scale(1.45); }
}
"""

# ---------------------------------------------------------------------------
# 9:16 Dynamic Shorts CSS (iPhone Dynamic Island-safe v2.5 + Dynamic Zoom Cuts!)
# ---------------------------------------------------------------------------

SHORTS_DIRECTOR_CSS = """
html, body { width: 1080px !important; height: 1920px !important; overflow: hidden !important; background: #090A0E !important; }
#app { will-change: auto !important; transform: none !important; transition: none !important; }
#__s_bg {
  position: fixed; inset: 0; z-index: 999980; pointer-events: none;
  background:
    radial-gradient(ellipse 760px 440px at 50% 13%, rgba(47,107,235,0.20), transparent 72%),
    radial-gradient(ellipse 640px 420px at 50% 82%, rgba(69,192,138,0.12), transparent 72%),
    linear-gradient(rgba(255,255,255,0.024) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,0.024) 1px, transparent 1px),
    #090A0E;
  background-size: 100% 100%, 100% 100%, 44px 44px, 44px 44px, 100% 100%;
}
/* Dynamic Island-safe Header (top: 150px) */
#__s_head {
  position: fixed; top: 150px; left: 36px; right: 36px; z-index: 999990;
  text-align: center; pointer-events: none;
  font-family: 'Inter', system-ui, sans-serif;
}
#__s_head .pill {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 7px 18px; border-radius: 999px;
  background: rgba(47,107,235,0.18); border: 1px solid rgba(108,155,255,0.48);
  color: #8FB4FF; font-size: 20px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase;
  margin-bottom: 10px;
}
#__s_head .h1 {
  font-size: 46px; font-weight: 900; line-height: 1.08; letter-spacing: -0.025em;
  color: #F4F6FA; text-shadow: 0 6px 24px rgba(0,0,0,0.65);
}
#__s_head .h1 .bad { color: #FF7580; }
#__s_head .h1 .ok  { color: #4FD89C; }
#__s_head .h1 .warn { color: #F5C35A; }

/* Live Lab4Net workspace stage cleanly framed inside 9:16 */
.ws {
  position: fixed !important;
  top: 344px !important; left: 26px !important; right: 26px !important;
  width: 1028px !important; height: 930px !important;
  z-index: 999985 !important;
  display: flex !important; flex-direction: column !important;
  grid-template-columns: 1fr !important;
  border-radius: 18px !important;
  border: 1.5px solid rgba(108,155,255,0.34) !important;
  box-shadow: 0 24px 64px rgba(0,0,0,0.72), 0 0 36px rgba(47,107,235,0.16) !important;
  overflow: hidden !important;
  background: #0D0E10 !important;
}
.ws > #ws-tasks, .ws__sidebar, .ws > .pane:first-child:has(#ws-tasks), #ws-tasks { display: none !important; }
.ws > .ws__main, .ws__right { flex: 1 1 auto !important; width: 100% !important; height: 100% !important; display: flex !important; flex-direction: column !important; min-height: 0 !important; }

/* Dynamic Short Framing Modes: split (default), map (big topology), console (big readable CLI!) */
#ws-map {
  flex: 0 0 410px !important; height: 410px !important;
  transition: flex-basis 0.55s cubic-bezier(0.22, 1, 0.36, 1), height 0.55s cubic-bezier(0.22, 1, 0.36, 1) !important;
  overflow: hidden !important;
}
#ws-map svg {
  transition: transform 0.62s cubic-bezier(0.22, 1, 0.36, 1) !important;
  transform-origin: 50% 50%;
}
.con, #ws-con, #ws-console {
  flex: 1 1 auto !important; min-height: 0 !important;
  transition: all 0.55s cubic-bezier(0.22, 1, 0.36, 1) !important;
}
.con__out {
  transition: font-size 0.45s cubic-bezier(0.22, 1, 0.36, 1), line-height 0.45s ease !important;
}

/* Mode: MAP FOCUS — Topology expands to 690px tall + vector zoom 1.24x */
body.l4n-short-map #ws-map {
  flex: 0 0 690px !important; height: 690px !important;
}
body.l4n-short-map #ws-map svg {
  transform: scale(1.06);
}

/* Mode: CONSOLE FOCUS — Map compacts to 220px, Console fills 710px with BIG phone-readable 21px CLI! */
body.l4n-short-console #ws-map {
  flex: 0 0 220px !important; height: 220px !important;
}
body.l4n-short-console .con__out,
body.l4n-short-console .con__out pre,
body.l4n-short-console .con__input {
  font-size: 20.5px !important;
  line-height: 1.44 !important;
}

/* Live status pill cleanly below IP addresses toggle inside .ws */
#__s_badge {
  position: fixed; top: 402px; right: 44px; z-index: 999992;
  pointer-events: none;
  padding: 8px 16px; border-radius: 999px;
  font-family: 'JetBrains Mono', monospace; font-size: 18px; font-weight: 800;
  background: rgba(13,16,24,0.94); border: 1.5px solid #6C9BFF; color: #9FC0FF;
  box-shadow: 0 10px 26px rgba(0,0,0,0.55);
  opacity: 0; transform: translateY(-6px) scale(0.95);
  transition: opacity 0.25s ease, transform 0.28s cubic-bezier(0.22,1,0.36,1);
}
#__s_badge.show { opacity: 1; transform: translateY(0) scale(1); }
#__s_badge.bad  { border-color: #FF6B77; color: #FF949D; background: rgba(46,12,18,0.95); }
#__s_badge.warn { border-color: #F5C35A; color: #FFE08E; background: rgba(42,30,10,0.95); }
#__s_badge.ok   { border-color: #45C08A; color: #7CF2BE; background: rgba(10,38,26,0.95); }

/* Proof card position inside 9:16 Short (sits cleanly over lower workspace) */
body.l4n-is-short #__l4n_proof {
  bottom: 660px;
  min-width: 920px; max-width: 960px;
  padding: 20px 26px;
}
body.l4n-is-short #__l4n_proof .pk { font-size: 16px; }
body.l4n-is-short #__l4n_proof pre { font-size: 24px; line-height: 1.42; }

/* Kinetic Word-Timestamped Captions (top: 1320px, flex-wrap prevents collapsed spaces!) */
#__s_cap {
  position: fixed; top: 1318px; left: 48px; right: 48px; z-index: 999992;
  min-height: 150px;
  display: flex; flex-wrap: wrap; justify-content: center; align-content: center;
  gap: 8px 15px;
  pointer-events: none;
  font-family: 'Inter', system-ui, sans-serif;
  font-size: 46px; font-weight: 900; line-height: 1.18; letter-spacing: -0.015em;
  color: #F2F4F8; text-shadow: 0 5px 18px rgba(0,0,0,0.85);
}
#__s_cap .w {
  display: inline-block; padding: 3px 8px; border-radius: 10px;
  transition: transform 0.10s ease, background 0.10s ease, color 0.10s ease;
}
#__s_cap .w.active {
  background: #2F6BEB; color: #FFFFFF; transform: scale(1.07);
  box-shadow: 0 6px 20px rgba(47,107,235,0.52);
}

/* CTA pill safely above Shorts/Reels bottom UI (top: 1515px) */
#__s_cta {
  position: fixed; top: 1515px; left: 50%; transform: translateX(-50%);
  z-index: 999991; pointer-events: none; white-space: nowrap;
  padding: 13px 28px; border-radius: 999px;
  background: rgba(15, 34, 28, 0.92);
  border: 1.5px solid rgba(69, 192, 138, 0.62);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.55);
  color: #7CF2BE; font-family: 'Inter', system-ui, sans-serif;
  font-size: 27px; font-weight: 800; letter-spacing: 0.01em;
}
"""

DIRECTOR_INIT_JS = r"""
(() => {
  // Create reusable overlay nodes on document.body (outside #app so camera zoom never moves them)
  const ensure = (id, html) => {
    let el = document.getElementById(id);
    if (!el) {
      el = document.createElement('div');
      el.id = id;
      if (html) el.innerHTML = html;
      document.body.appendChild(el);
    }
    return el;
  };
  ensure('__l4n_curtain', '');
  ensure('__l4n_chapter', '<span class="dot"></span><span class="txt"></span>');
  ensure('__l4n_callout', '<div class="ck"></div><div class="ct"></div>');
  ensure('__l4n_proof', '<div class="pk"></div><pre></pre>');
  ensure('__l4n_cursor',
    '<svg viewBox="0 0 28 28" width="28" height="28"><path d="M5 3l17 11.2-7.5 1.7-3.4 7.1L5 3z" fill="#FFFFFF" stroke="#0B0E14" stroke-width="2.1" stroke-linejoin="round"/></svg>'
  );
  ensure('__l4n_ripple', '');

  window.__l4nCursorMove = (x, y) => {
    const cur = document.getElementById('__l4n_cursor');
    if (!cur) return;
    const pos = `translate3d(${x.toFixed(1)}px, ${y.toFixed(1)}px, 0)`;
    cur.style.setProperty('--cur-pos', pos);
    cur.style.transform = pos + ' scale(1)';
    cur.classList.add('show');
  };

  window.__l4nCursorClick = (x, y, okColor = false) => {
    const cur = document.getElementById('__l4n_cursor');
    const rip = document.getElementById('__l4n_ripple');
    if (cur) {
      window.__l4nCursorMove(x, y);
      cur.classList.add('clicking');
      setTimeout(() => cur.classList.remove('clicking'), 130);
    }
    if (rip) {
      rip.className = okColor ? 'ok' : '';
      rip.style.left = x.toFixed(1) + 'px';
      rip.style.top = y.toFixed(1) + 'px';
      void rip.offsetWidth;
      rip.classList.add('pulse');
    }
  };

  window.__l4nCursorHide = () => {
    const cur = document.getElementById('__l4n_cursor');
    if (cur) cur.classList.remove('show');
  };

  window.__l4nSetCurtain = (on) => {
    document.getElementById('__l4n_curtain').style.display = on ? 'block' : 'none';
  };

  window.__l4nChapter = (text) => {
    const el = document.getElementById('__l4n_chapter');
    if (!text) { el.classList.remove('show'); return; }
    el.querySelector('.txt').textContent = text;
    el.classList.add('show');
  };

  window.__l4nCallout = (kind, kicker, html) => {
    const el = document.getElementById('__l4n_callout');
    if (!kicker) { el.classList.remove('show'); return; }
    el.className = kind || '';
    el.querySelector('.ck').textContent = kicker;
    el.querySelector('.ct').innerHTML = html;
    void el.offsetWidth;
    el.classList.add('show');
  };

  window.__l4nProofCard = (kind, kicker, text) => {
    const el = document.getElementById('__l4n_proof');
    if (!text) { el.classList.remove('show'); return; }
    el.className = kind || '';
    el.querySelector('.pk').textContent = kicker || 'CLI PROOF';
    el.querySelector('pre').textContent = text;
    void el.offsetWidth;
    el.classList.add('show');
  };

  // Transform-invariant offsetParent camera (Lawrence Systems crisp 1080p vector zoom/pan)
  window.__l4nCam = (selector, scale = 1.0, alignX = 0.5, alignY = 0.5) => {
    const app = document.getElementById('app') || document.body.firstElementChild;
    if (!app) return;
    if (!selector || scale <= 1.001) {
      app.style.transform = 'translate3d(0px, 0px, 0px) scale(1)';
      return;
    }
    const target =
      document.querySelector(selector) ||
      (selector === '.con' ? document.querySelector('#ws-console, .console') : null);
    if (!target) return;
    let ox = 0, oy = 0, cur = target;
    while (cur && cur !== app && cur !== document.body) {
      ox += cur.offsetLeft || 0;
      oy += cur.offsetTop || 0;
      cur = cur.offsetParent;
    }
    const tw = target.offsetWidth || 400;
    const th = target.offsetHeight || 300;
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const focusX = ox + tw * alignX;
    const focusY = oy + th * alignY;
    let tx = vw * alignX - focusX * scale;
    let ty = vh * alignY - focusY * scale;
    // Clamp strictly so zero blank edges ever appear
    tx = Math.min(0, Math.max(vw * (1 - scale), tx));
    ty = Math.min(0, Math.max(vh * (1 - scale), ty));
    app.style.transform = `translate3d(${tx.toFixed(1)}px, ${ty.toFixed(1)}px, 0px) scale(${scale.toFixed(4)})`;
  };

  // Live Console Line Highlighter: highlights exact smoking-gun lines inside .con__out
  window.__l4nClearHighlightCLI = () => {
    const out = document.querySelector('.con__out');
    if (!out) return;
    out.querySelectorAll('.l4n-cli-hl').forEach(el => {
      el.classList.remove('l4n-cli-hl', 'warn', 'bad', 'ok');
    });
    out.querySelectorAll('.l4n-cli-dim').forEach(el => el.classList.remove('l4n-cli-dim'));
  };

  window.__l4nHighlightCLI = (patterns, kind = 'warn', dimOthers = true) => {
    const out = document.querySelector('.con__out');
    if (!out) return 0;
    window.__l4nClearHighlightCLI();
    const list = Array.isArray(patterns) ? patterns : [patterns];
    const rxs = list.map(p => new RegExp(p, 'i'));

    // Handle both element-per-line terminals and single <pre>/text-node terminals
    let children = Array.from(out.children);
    if (children.length <= 2) {
      // Split text content into clean span lines while preserving scroll
      const raw = out.innerText || out.textContent || '';
      const lines = raw.split('\n');
      out.innerHTML = '';
      for (const ln of lines) {
        const div = document.createElement('div');
        div.textContent = ln.length ? ln : ' ';
        out.appendChild(div);
      }
      children = Array.from(out.children);
    }

    let matched = 0;
    let lastMatch = null;
    for (const el of children) {
      const txt = el.textContent || '';
      const hit = rxs.some(rx => rx.test(txt));
      if (hit) {
        el.classList.add('l4n-cli-hl', kind || 'warn');
        matched++;
        lastMatch = el;
      } else if (dimOthers) {
        el.classList.add('l4n-cli-dim');
      }
    }
    if (lastMatch) {
      lastMatch.scrollIntoView({ block: 'center', behavior: 'instant' });
    }
    return matched;
  };

  // Dynamic 9:16 Short helpers
  window.__l4nInitShort = (pillText, headlineHtml, ctaText) => {
    document.body.classList.add('l4n-is-short');
    ensure('__s_bg', '');
    const head = ensure('__s_head', '<div class="pill"></div><div class="h1"></div>');
    head.querySelector('.pill').textContent = pillText;
    head.querySelector('.h1').innerHTML = headlineHtml;
    ensure('__s_badge', '');
    ensure('__s_cap', '');
    const cta = ensure('__s_cta', '');
    cta.textContent = ctaText;
  };

  window.__l4nShortMode = (mode = 'split') => {
    document.body.classList.remove('l4n-short-map', 'l4n-short-console');
    if (mode === 'map') document.body.classList.add('l4n-short-map');
    if (mode === 'console') document.body.classList.add('l4n-short-console');
  };

  window.__l4nShortBadge = (kind, text) => {
    const el = document.getElementById('__s_badge');
    if (!el) return;
    if (!text) { el.classList.remove('show'); return; }
    el.className = kind || '';
    el.textContent = text;
    void el.offsetWidth;
    el.classList.add('show');
  };

  // Exact ElevenLabs word-timestamped kinetic captions (6-word rolling window)
  window.__l4nStartShortCaptions = (words, chunkSize = 6) => {
    const cap = document.getElementById('__s_cap');
    if (!cap || !words || !words.length) return;
    const t0 = performance.now() / 1000;
    let lastChunkIdx = -1;
    let lastWordIdx = -1;

    function tick() {
      const elapsed = performance.now() / 1000 - t0;
      // Find active word
      let active = -1;
      for (let i = 0; i < words.length; i++) {
        if (elapsed >= words[i].start - 0.03) active = i;
        else break;
      }
      if (active >= 0) {
        const chunkIdx = Math.floor(active / chunkSize);
        if (chunkIdx !== lastChunkIdx) {
          lastChunkIdx = chunkIdx;
          const slice = words.slice(chunkIdx * chunkSize, (chunkIdx + 1) * chunkSize);
          cap.innerHTML = slice.map((w, j) => {
            const gi = chunkIdx * chunkSize + j;
            const esc = w.word.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
            return `<span class="w" data-i="${gi}">${esc}</span>`;
          }).join('');
        }
        if (active !== lastWordIdx) {
          lastWordIdx = active;
          cap.querySelectorAll('.w.active').forEach(el => el.classList.remove('active'));
          const cur = cap.querySelector(`.w[data-i="${active}"]`);
          if (cur) cur.classList.add('active');
        }
      }
      if (elapsed <= words[words.length - 1].end + 0.6) {
        requestAnimationFrame(tick);
      }
    }
    requestAnimationFrame(tick);
  };
})();
"""


def inject_director(page, *, is_short: bool = False):
    """Install Lab4Net Studio v3 runtime overlays & camera helpers into a Playwright page."""
    page.add_style_tag(content=LONGFORM_DIRECTOR_CSS)
    if is_short:
        page.add_style_tag(content=SHORTS_DIRECTOR_CSS)
    page.evaluate(DIRECTOR_INIT_JS)


@dataclass
class SceneDirector:
    """High-level scene controller that drives the live UI AND auto-logs synced SFX events."""

    page: object
    scene_offset: float = 0.0
    t0: float = field(default_factory=time.monotonic)
    sfx_events: list[SfxEvent] = field(default_factory=list)

    def reset_clock(self, scene_offset: float = 0.0):
        self.scene_offset = scene_offset
        self.t0 = time.monotonic()

    @property
    def elapsed(self) -> float:
        return time.monotonic() - self.t0

    def log_sfx(self, name: str, *, gain_db: float | None = None, duration_sec: float | None = None, delay: float = 0.0):
        self.sfx_events.append(
            SfxEvent(
                time_sec=round(self.scene_offset + self.elapsed + delay, 4),
                name=name,
                gain_db=gain_db,
                duration_sec=duration_sec,
            )
        )

    def wait_until(self, target_sec: float):
        rem = target_sec - self.elapsed
        if rem > 0.01:
            self.page.wait_for_timeout(int(rem * 1000))

    def cam(self, selector: str | None = None, scale: float = 1.0, align_x: float = 0.5, align_y: float = 0.5, whoosh: bool = True):
        if whoosh:
            self.log_sfx("whoosh_cam")
        self.page.evaluate(
            "([sel, sc, ax, ay]) => window.__l4nCam(sel, sc, ax, ay)",
            [selector, scale, align_x, align_y],
        )

    def short_mode(self, mode: str, whoosh: bool = True):
        if whoosh:
            self.log_sfx("whoosh_cam")
        self.page.evaluate("(m) => window.__l4nShortMode(m)", mode)

    def short_badge(self, kind: str, text: str, sfx: str | None = "pop_callout"):
        if sfx and text:
            self.log_sfx(sfx)
        self.page.evaluate("([k, t]) => window.__l4nShortBadge(k, t)", [kind, text])

    def chapter(self, text: str):
        self.page.evaluate("(t) => window.__l4nChapter(t)", text)

    def callout(self, kind: str, kicker: str, html: str, sfx: str | None = "pop_callout"):
        if sfx and kicker:
            self.log_sfx(sfx)
        self.page.evaluate("([k, c, h]) => window.__l4nCallout(k, c, h)", [kind, kicker, html])

    def highlight_cli(self, patterns: str | list[str], kind: str = "warn", dim_others: bool = True, sfx: str | None = "pop_callout") -> int:
        if sfx:
            self.log_sfx(sfx)
        return int(
            self.page.evaluate(
                "([p, k, d]) => window.__l4nHighlightCLI(p, k, d)",
                [patterns, kind, dim_others],
            )
        )

    def clear_highlight_cli(self):
        self.page.evaluate("() => window.__l4nClearHighlightCLI()")

    def proof_card(self, kind: str, kicker: str, text: str, sfx: str | None = "pop_callout"):
        if sfx and text:
            self.log_sfx(sfx)
        self.page.evaluate("([k, c, t]) => window.__l4nProofCard(k, c, t)", [kind, kicker, text])

    def glide_click(self, locator_or_selector, *, ok_ripple: bool = False, sfx: str | None = "pop_callout"):
        """Smoothly glide the animated cursor to an element, pulse click ripple, and click it."""
        loc = self.page.locator(locator_or_selector).first if isinstance(locator_or_selector, str) else locator_or_selector
        box = loc.bounding_box()
        if box:
            cx = box["x"] + box["width"] * 0.5
            cy = box["y"] + box["height"] * 0.5
            self.page.evaluate("([x, y]) => window.__l4nCursorMove(x, y)", [cx, cy])
            self.page.wait_for_timeout(390)
            if sfx:
                self.log_sfx(sfx)
            self.page.evaluate("([x, y, ok]) => window.__l4nCursorClick(x, y, ok)", [cx, cy, ok_ripple])
            self.page.wait_for_timeout(90)
        loc.click()

    def hide_cursor(self):
        self.page.evaluate("() => window.__l4nCursorHide()")

    def type_cmd(self, cmd: str, char_ms: int = 34, with_sfx: bool = True):
        inp = self.page.locator(".con__input")
        inp.click()
        if cmd == "<cr>":
            if with_sfx:
                self.log_sfx("key_enter")
            self.page.keyboard.press("Enter")
            return
        start_t = self.elapsed
        if with_sfx:
            est_dur = max(0.22, (len(cmd) * char_ms) / 1000.0)
            self.log_sfx("key_type", duration_sec=est_dur)
        inp.type(cmd, delay=char_ms)
        self.page.wait_for_timeout(85)
        if with_sfx:
            self.log_sfx("key_enter")
        self.page.keyboard.press("Enter")
        return self.elapsed - start_t

    def start_short_captions(self, words: list[dict], chunk_size: int = 6):
        self.page.evaluate(
            "([w, c]) => window.__l4nStartShortCaptions(w, c)",
            [words, chunk_size],
        )

    def save_sfx_json(self, path: str):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                [
                    {
                        "time_sec": e.time_sec,
                        "name": e.name,
                        "gain_db": e.gain_db,
                        "duration_sec": e.duration_sec,
                    }
                    for e in self.sfx_events
                ],
                f,
                indent=2,
            )
