"""Python bridge for rendering deterministic 1080p Remotion motion graphics in Lab4Net Studio v3."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
REMOTION_DIR = os.path.join(STUDIO_DIR, "remotion")


def _find_browser_executable() -> str | None:
    for candidate in (
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ):
        if os.path.exists(candidate):
            return candidate
    return shutil.which("google-chrome") or shutil.which("chromium")


def render_motion_scene(
    composition_id: str,
    props: dict,
    duration_sec: float,
    out_mp4: str,
    *,
    crf: int = 14,
    concurrency: int = 2,
) -> str:
    """Render one Remotion composition frame-by-frame to crisp 1080p CFR 30fps H.264."""
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    merged_props = dict(props)
    merged_props["durationSec"] = round(float(duration_sec), 3)

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(merged_props, tf, indent=2)
        props_path = tf.name

    try:
        cmd = [
            "npx",
            "remotion",
            "render",
            "src/index.ts",
            composition_id,
            os.path.abspath(out_mp4),
            f"--props={props_path}",
            f"--crf={crf}",
            f"--concurrency={concurrency}",
            "--pixel-format=yuv420p",
            "--codec=h264",
            "--muted",
            "--log=error",
        ]
        browser = _find_browser_executable()
        if browser:
            cmd.append(f"--browser-executable={browser}")

        subprocess.run(cmd, cwd=REMOTION_DIR, check=True)
    finally:
        try:
            os.remove(props_path)
        except OSError:
            pass

    return out_mp4
