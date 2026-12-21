"""Hybrid 3D/Lighting Thumbnail Studio & 160px Mobile-Feed QA for Lab4Net Studio v3 (Phase 3).

Composites our subtle reusable 3D hardware/lighting backdrops (`studio/assets/thumbs/`)
with razor-sharp Inter + JetBrains Mono vector typography and an optional focused
SVG topology/CLI card — plus automatically generates a side-by-side 160px phone-feed
QA sheet on both YouTube Dark & Light backgrounds!
"""

from __future__ import annotations

import base64
import os
import re
from playwright.sync_api import sync_playwright

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
THUMBS_ASSETS_DIR = os.path.join(STUDIO_DIR, "assets", "thumbs")
FONTS_DIR = os.path.join(STUDIO_DIR, "remotion", "public", "fonts")

BACKDROPS = {
    "fiber_cut": os.path.join(THUMBS_ASSETS_DIR, "bg_fiber_cut.jpg"),
    "switch_glow": os.path.join(THUMBS_ASSETS_DIR, "bg_switch_glow.jpg"),
    "datacenter_blue": os.path.join(THUMBS_ASSETS_DIR, "bg_datacenter_blue.jpg"),
}

# Common root-cause spoilers to warn about on mystery Troubleshooting Breakouts
BREAKOUT_SPOILER_WORDS = (
    "duplex mismatch",
    "ip helper-address",
    "nat inside",
    "transport input",
    "no ip routing",
    "passive-interface",
    "err-disabled",
    "wildcard mask",
)


def _data_uri(path: str, mime: str) -> str:
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def check_breakout_spoilers(text: str) -> list[str]:
    low = text.lower()
    return [w for w in BREAKOUT_SPOILER_WORDS if w in low]


def render_thumbnail(
    out_png: str,
    *,
    backdrop: str = "switch_glow",
    badge: str = "CCNA V2.0 CHALLENGE",
    badge_accent: str = "warn",  # blue | ok | warn | bad
    headline_lines: list[tuple[str, str]],  # [(text, color_class: white|ok|bad|warn|blue), ...]
    subpill: str = "",
    right_card_html: str = "",
    footer_left: str = "Free Browser IOS Lab · No Install",
    is_breakout: bool = False,
    allow_spoiler: bool = False,
) -> str:
    """Render a 1280x720 high-contrast hybrid 3D + vector YouTube thumbnail."""
    full_text = " ".join([badge, subpill] + [t for t, _ in headline_lines])
    if is_breakout and not allow_spoiler:
        spoilers = check_breakout_spoilers(full_text)
        if spoilers:
            raise ValueError(
                f"Breakout thumbnail contains root-cause spoiler(s): {spoilers}. "
                "Keep Troubleshooting thumbnails mystery-driven (or pass allow_spoiler=True)."
            )

    bg_path = BACKDROPS.get(backdrop, backdrop)
    bg_uri = _data_uri(bg_path, "image/jpeg")
    inter_uri = _data_uri(os.path.join(FONTS_DIR, "inter-latin-wght-normal.woff2"), "font/woff2")
    mono_uri = _data_uri(os.path.join(FONTS_DIR, "jetbrains-mono-latin-400-normal.woff2"), "font/woff2")

    accent_css = {
        "blue": ("rgba(47,107,235,0.24)", "rgba(108,155,255,0.68)", "#9CC0FF"),
        "ok": ("rgba(69,192,138,0.22)", "rgba(69,192,138,0.72)", "#7CF2BE"),
        "warn": ("rgba(245,195,90,0.22)", "rgba(245,195,90,0.75)", "#FFE08B"),
        "bad": ("rgba(255,107,119,0.24)", "rgba(255,107,119,0.75)", "#FFA2AA"),
    }[badge_accent]

    color_map = {
        "white": "#FFFFFF",
        "ok": "#48DE9B",
        "bad": "#FF6874",
        "warn": "#F8C858",
        "blue": "#74A4FF",
    }

    lines_html = "\n".join(
        f'<div class="hl" style="color:{color_map.get(col, col)}">{txt}</div>'
        for txt, col in headline_lines
    )
    subpill_html = f'<div class="subpill">{subpill}</div>' if subpill else ""
    right_html = f'<div class="right-card">{right_card_html}</div>' if right_card_html else ""

    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
@font-face {{ font-family: 'Inter'; src: url('{inter_uri}') format('woff2'); font-weight: 100 900; }}
@font-face {{ font-family: 'JetBrains Mono'; src: url('{mono_uri}') format('woff2'); font-weight: 400 700; }}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: 1280px; height: 720px; overflow: hidden;
  background: #0B0D12; color: #FFFFFF;
  font-family: 'Inter', system-ui, sans-serif;
  -webkit-font-smoothing: antialiased;
}}
.bg {{
  position: fixed; inset: 0;
  background: url('{bg_uri}') center/cover no-repeat;
  transform: scale(1.02);
}}
.scrim {{
  position: fixed; inset: 0;
  background:
    linear-gradient(90deg, rgba(8,10,15,0.95) 0%, rgba(8,10,15,0.88) 44%, rgba(8,10,15,0.34) 76%, rgba(8,10,15,0.52) 100%),
    linear-gradient(180deg, rgba(8,10,15,0.48) 0%, rgba(8,10,15,0.06) 36%, rgba(8,10,15,0.08) 70%, rgba(8,10,15,0.72) 100%);
}}
.wrap {{
  position: relative; z-index: 2; width: 100%; height: 100%;
  padding: 44px 56px 40px;
  display: flex; flex-direction: column; justify-content: space-between;
}}
.top {{ display: flex; align-items: center; justify-content: space-between; }}
.brand {{ display: flex; align-items: center; gap: 14px; font-size: 29px; font-weight: 800; letter-spacing: -0.02em; }}
.badge {{
  padding: 9px 22px; border-radius: 999px;
  background: {accent_css[0]}; border: 2px solid {accent_css[1]}; color: {accent_css[2]};
  font-size: 20px; font-weight: 900; letter-spacing: 0.08em; text-transform: uppercase;
  backdrop-filter: blur(8px);
}}
.mid {{ display: flex; align-items: center; justify-content: space-between; gap: 36px; }}
.left {{ display: flex; flex-direction: column; align-items: flex-start; gap: 12px; max-width: 720px; }}
.hl {{
  font-size: 108px; font-weight: 900; line-height: 0.98; letter-spacing: -0.035em;
  white-space: nowrap;
  text-shadow: 0 10px 34px rgba(0,0,0,0.82), 0 0 28px rgba(0,0,0,0.45);
}}
.subpill {{
  margin-top: 12px;
  padding: 13px 26px; border-radius: 14px;
  background: rgba(14, 19, 30, 0.90);
  border: 2px solid rgba(108, 155, 255, 0.65);
  box-shadow: 0 14px 36px rgba(0,0,0,0.55);
  font-size: 32px; font-weight: 900; letter-spacing: 0.03em; color: #F2F5FA;
  white-space: nowrap;
}}
.right-card {{
  padding: 22px 26px; border-radius: 20px;
  background: rgba(10, 13, 20, 0.86);
  border: 2px solid rgba(255, 255, 255, 0.16);
  box-shadow: 0 26px 64px rgba(0,0,0,0.75);
  backdrop-filter: blur(12px);
  transform: perspective(900px) rotateY(-6deg) rotateX(2deg);
}}
.foot {{
  display: flex; align-items: center; justify-content: space-between;
  font-size: 22px; font-weight: 700; color: rgba(226, 232, 244, 0.85);
}}
.url {{ font-family: 'JetBrains Mono', monospace; color: #74A4FF; font-weight: 800; }}
</style>
</head>
<body>
  <div class="bg"></div>
  <div class="scrim"></div>
  <div class="wrap">
    <div class="top">
      <div class="brand">
        <svg viewBox="0 0 32 32" width="42" height="42">
          <rect width="32" height="32" rx="7" fill="#2F6BEB"/>
          <path d="M10 9v9.5a4.5 4.5 0 0 0 4.5 4.5H22" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round"/>
          <circle cx="10" cy="9" r="3.25" fill="#fff"/>
          <circle cx="22.5" cy="23" r="3.25" fill="#fff"/>
          <circle cx="16.5" cy="23" r="2.4" fill="#fff"/>
        </svg>
        <span>Lab4Net</span>
      </div>
      <div class="badge">{badge}</div>
    </div>
    <div class="mid">
      <div class="left">
        {lines_html}
        {subpill_html}
      </div>
      {right_html}
    </div>
    <div class="foot">
      <span>{footer_left}</span>
      <span class="url">lab4net.com</span>
    </div>
  </div>
</body>
</html>"""

    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 1280, "height": 720})
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(120)
        page.screenshot(path=out_png, type="png")
        b.close()
    return out_png


def render_mobile_qa_sheet(thumb_paths: list[tuple[str, str]], out_png: str) -> str:
    """Render a side-by-side 160px phone-feed & 320px desktop QA sheet (Dark + Light YT chrome)."""
    cards = []
    for label, path in thumb_paths:
        uri = _data_uri(path, "image/png")
        cards.append(
            f"""
            <div class="row">
              <div class="lbl">{label}</div>
              <div class="grid">
                <div class="panel dark">
                  <div class="cap">YouTube Dark · 320px Desktop Feed</div>
                  <img src="{uri}" width="320" height="180">
                </div>
                <div class="panel dark">
                  <div class="cap">iPhone Feed · 160px</div>
                  <img src="{uri}" width="160" height="90">
                </div>
                <div class="panel light">
                  <div class="cap">YouTube Light · 160px</div>
                  <img src="{uri}" width="160" height="90">
                </div>
              </div>
            </div>"""
        )

    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, sans-serif; }}
body {{ background: #12141A; color: #F0F3F8; padding: 28px; width: 920px; }}
h1 {{ font-size: 20px; font-weight: 800; margin-bottom: 18px; color: #8AB2FF; }}
.row {{ margin-bottom: 22px; }}
.lbl {{ font-size: 14px; font-weight: 700; margin-bottom: 8px; color: #D4DBE8; }}
.grid {{ display: flex; gap: 16px; align-items: flex-start; }}
.panel {{ padding: 12px; border-radius: 12px; border: 1px solid #2A2F3D; }}
.panel.dark {{ background: #0F0F0F; color: #AAA; }}
.panel.light {{ background: #FFFFFF; color: #444; }}
.cap {{ font-size: 11px; font-weight: 700; margin-bottom: 8px; }}
img {{ display: block; border-radius: 8px; }}
</style></head>
<body>
  <h1>Lab4Net Thumbnail 160px Mobile-Feed &amp; Dark/Light QA Sheet</h1>
  {''.join(cards)}
</body></html>"""

    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page(viewport={"width": 920, "height": 100 + 270 * len(thumb_paths)})
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(120)
        page.screenshot(path=out_png, type="png", full_page=True)
        b.close()
    return out_png
