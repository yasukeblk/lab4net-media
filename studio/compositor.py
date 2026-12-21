"""Zero-drift FFmpeg xfade video compositor & broadcast H.264 encoder for Lab4Net Studio v3.

Replaces repetitive fade-to-black dip-outs with smooth 0.28s ``xfade`` transitions
(``smoothleft``, ``fade``, ``wipeleft``, ``dissolve``) while keeping total timeline
duration and per-scene audio/SRT/SFX timestamps 100% locked (zero sync drift!).
"""

from __future__ import annotations

import os
import subprocess
from typing import Sequence


def _normalize_clip(
    src_mp4: str,
    target_dur: float,
    out_mp4: str,
    *,
    width: int,
    height: int,
    fps: int = 30,
    extra_tail: float = 0.0,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
) -> str:
    """Normalize clip to exact CFR, resolution, yuv420p, and exact duration (+ optional xfade tail)."""
    desired = target_dur + extra_tail
    actual = float(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                src_mp4,
            ],
            text=True,
        ).strip()
    )
    pad = max(0.0, desired - actual + 0.06)

    vf = [
        f"fps={fps}",
        f"scale={width}:{height}:force_original_aspect_ratio=decrease",
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=#0D0E10",
        "setsar=1",
    ]
    if pad > 0:
        vf.append(f"tpad=stop_mode=clone:stop_duration={pad:.4f}")
    if fade_in > 0:
        vf.append(f"fade=t=in:st=0:d={fade_in:.3f}")
    if fade_out > 0:
        vf.append(f"fade=t=out:st={max(0.0, desired - fade_out):.3f}:d={fade_out:.3f}")
    vf.append("format=yuv420p")

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            src_mp4,
            "-t",
            f"{desired:.4f}",
            "-vf",
            ",".join(vf),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "15",
            "-an",
            out_mp4,
        ],
        check=True,
        stderr=subprocess.DEVNULL,
    )
    return out_mp4


def compose_with_xfade(
    clips: Sequence[tuple[str, float, str | None]],
    final_audio: str,
    out_mp4: str,
    work_dir: str,
    *,
    width: int = 1920,
    height: int = 1080,
    fps: int = 30,
    xfade_dur: float = 0.28,
    default_transition: str = "fade",
    polish_filter: bool = True,
) -> str:
    """Stitch ``clips`` (list of ``(clip_path, scene_duration, transition_to_next)``) with zero-drift xfade.

    Key math that guarantees ZERO audio/SRT drift:
    - Each clip ``i < N - 1`` is padded by ``+xfade_dur`` at its tail (frozen final frame).
    - Transition ``i`` starts at exact global offset ``sum(dur[0..i])`` (wait: minus 0!).
      Because clip ``i`` has length ``dur[i] + xfade_dur``, overlapping clip ``i+1`` by
      ``xfade_dur`` starting at ``offset_i = sum(dur[0..i])`` means clip ``i+1``'s
      frame 0 lands at exact global time ``sum(dur[0..i])`` — matching audio scene
      concatenation to the millisecond!
    """
    os.makedirs(work_dir, exist_ok=True)
    n = len(clips)
    assert n >= 1, "Need at least one clip to compose."

    norm_paths: list[str] = []
    for i, (src, dur, _tr) in enumerate(clips):
        is_first = i == 0
        is_last = i == n - 1
        out_c = os.path.join(work_dir, f"norm_{i:02d}.mp4")
        _normalize_clip(
            src,
            dur,
            out_c,
            width=width,
            height=height,
            fps=fps,
            extra_tail=0.0 if is_last else xfade_dur,
            fade_in=0.22 if is_first else 0.0,
            fade_out=0.55 if is_last else 0.0,
        )
        norm_paths.append(out_c)

    polish = "unsharp=3:3:0.55:3:3:0.0,eq=contrast=1.03:saturation=1.04," if polish_filter else ""

    if n == 1:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                norm_paths[0],
                "-i",
                final_audio,
                "-vf",
                f"{polish}fps={fps},format=yuv420p",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "libx264",
                "-profile:v",
                "high",
                "-level:v",
                "4.2",
                "-crf",
                "14",
                "-preset",
                "fast",
                "-g",
                str(fps * 2),
                "-bf",
                "2",
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                "-shortest",
                out_mp4,
            ],
            check=True,
            stderr=subprocess.DEVNULL,
        )
        return out_mp4

    cmd = ["ffmpeg", "-y"]
    for p in norm_paths:
        cmd += ["-i", p]
    cmd += ["-i", final_audio]

    fg: list[str] = []
    prev = "[0:v]"
    running_offset = 0.0
    for i in range(n - 1):
        running_offset += clips[i][1]
        tr = clips[i][2] or default_transition
        nxt = f"[{i + 1}:v]"
        out_lbl = f"[xf{i}]" if i < n - 2 else "[v_xf]"
        fg.append(
            f"{prev}{nxt}xfade=transition={tr}:duration={xfade_dur:.3f}:offset={running_offset:.4f}{out_lbl}"
        )
        prev = out_lbl

    fg.append(f"[v_xf]{polish}fps={fps},format=yuv420p[v_out]")

    cmd += [
        "-filter_complex",
        ";".join(fg),
        "-map",
        "[v_out]",
        "-map",
        f"{n}:a:0",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level:v",
        "4.2",
        "-crf",
        "14",
        "-preset",
        "fast",
        "-g",
        str(fps * 2),
        "-bf",
        "2",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        "-shortest",
        out_mp4,
    ]
    subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)
    return out_mp4
