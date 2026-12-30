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
    concurrency: int = 4,
    active_anim_sec: float | None = None,
) -> str:
    """Render one Remotion composition frame-by-frame to crisp 1080p CFR 30fps H.264.

    If ``active_anim_sec`` is set (< ``duration_sec``), Remotion renders only the
    active motion window and FFmpeg cleanly holds the final frame with ``tpad``
    for the remaining duration — 5–8x faster on slides whose springs finish early!
    """
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    render_dur = min(float(duration_sec), float(active_anim_sec)) if active_anim_sec else float(duration_sec)
    needs_hold = render_dur + 0.05 < float(duration_sec)
    raw_out = out_mp4 + ".anim.mp4" if needs_hold else out_mp4

    merged_props = dict(props)
    merged_props["durationSec"] = round(render_dur, 3)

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
            os.path.abspath(raw_out),
            f"--props={props_path}",
            f"--crf={crf}",
            f"--concurrency={concurrency}",
            "--image-format=jpeg",
            "--jpeg-quality=96",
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

    if needs_hold:
        pad_dur = float(duration_sec) - render_dur + 0.10
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                raw_out,
                "-vf",
                f"fps=30,tpad=stop_mode=clone:stop_duration={pad_dur:.4f},format=yuv420p",
                "-t",
                f"{float(duration_sec):.4f}",
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                str(crf),
                "-an",
                out_mp4,
            ],
            check=True,
            stderr=subprocess.DEVNULL,
        )
        try:
            os.remove(raw_out)
        except OSError:
            pass

    return out_mp4
