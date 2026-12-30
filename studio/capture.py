"""High-bitrate Chrome DevTools Protocol (CDP) screencast recorder for Lab4Net Studio v3.

Replaces Playwright's variable-framerate ~25fps VP8 ``record_video_dir`` with a
real-time CDP ``Page.startScreencast`` capture that records exact wall-clock PTS
timestamps per frame and encodes rock-solid 30fps CFR H.264 (CRF 14) with zero
VP8 smear on thin 1px topology lines and zero black-curtain slicing drift.
"""

from __future__ import annotations

import base64
import os
import subprocess
import time
from dataclasses import dataclass, field


@dataclass
class CDPRecorder:
    """Attach to a Playwright page via CDP and capture exact-PTS H.264 clips."""

    page: object
    work_dir: str
    width: int = 1920
    height: int = 1080
    fps: int = 30
    quality: int = 94
    fmt: str = "jpeg"  # "jpeg" (q=94) is crisp & super fast; "png" is lossless
    _cdp: object = field(default=None, init=False)
    _recording: bool = field(default=False, init=False)
    _t_start: float = field(default=0.0, init=False)
    _frames: list[tuple[float, str]] = field(default_factory=list, init=False)
    _frame_dir: str = field(default="", init=False)
    _idx: int = field(default=0, init=False)

    def start(self, clip_name: str = "scene"):
        """Start capturing CDP compositor frames for a single scene."""
        self._frame_dir = os.path.join(self.work_dir, f"cdp_{clip_name}")
        os.makedirs(self._frame_dir, exist_ok=True)
        self._frames = []
        self._idx = 0

        if self._cdp is None:
            self._cdp = self.page.context.new_cdp_session(self.page)
            self._cdp.on("Page.screencastFrame", self._on_frame)

        self._t_start = time.monotonic()
        self._recording = True
        self._cdp.send(
            "Page.startScreencast",
            {
                "format": self.fmt,
                "quality": self.quality,
                "maxWidth": self.width,
                "maxHeight": self.height,
                "everyNthFrame": 1,
            },
        )
        # Force an immediate initial paint frame so t=0 is never empty
        try:
            ext = "jpg" if self.fmt == "jpeg" else "png"
            first = os.path.join(self._frame_dir, f"f_{self._idx:06d}.{ext}")
            self.page.screenshot(
                path=first,
                type=self.fmt,
                **({"quality": self.quality} if self.fmt == "jpeg" else {}),
            )
            self._frames.append((0.0, first))
            self._idx += 1
        except Exception:
            pass

    def _on_frame(self, params: dict):
        sid = params.get("sessionId")
        if sid is not None and self._cdp is not None:
            try:
                self._cdp.send("Page.screencastFrameAck", {"sessionId": sid})
            except Exception:
                pass
        if not self._recording:
            return
        ts = max(0.0, time.monotonic() - self._t_start)
        raw = base64.b64decode(params["data"])
        ext = "jpg" if self.fmt == "jpeg" else "png"
        fpath = os.path.join(self._frame_dir, f"f_{self._idx:06d}.{ext}")
        with open(fpath, "wb") as f:
            f.write(raw)
        self._frames.append((ts, fpath))
        self._idx += 1

    def stop_and_encode(self, out_mp4: str, target_duration: float | None = None, cleanup_frames: bool = True) -> str:
        """Stop CDP capture and encode exact-PTS CFR H.264 clip."""
        self._recording = False
        total_elapsed = max(0.2, time.monotonic() - self._t_start)
        if self._cdp is not None:
            try:
                self._cdp.send("Page.stopScreencast")
            except Exception:
                pass

        # Grab final frame so tail matches end state cleanly
        try:
            ext = "jpg" if self.fmt == "jpeg" else "png"
            last = os.path.join(self._frame_dir, f"f_{self._idx:06d}.{ext}")
            self.page.screenshot(
                path=last,
                type=self.fmt,
                **({"quality": self.quality} if self.fmt == "jpeg" else {}),
            )
            self._frames.append((total_elapsed, last))
            self._idx += 1
        except Exception:
            pass

        if not self._frames:
            raise RuntimeError("CDPRecorder captured zero frames.")

        # Sort by monotonic timestamp and write FFmpeg concat demuxer with exact per-frame durations
        self._frames.sort(key=lambda x: x[0])
        end_time = target_duration if target_duration is not None else total_elapsed
        concat_txt = os.path.join(self._frame_dir, "frames.ffconcat")
        with open(concat_txt, "w", encoding="utf-8") as f:
            f.write("ffconcat version 1.0\n")
            for i, (t_cur, fpath) in enumerate(self._frames):
                if i + 1 < len(self._frames):
                    dur = max(0.005, self._frames[i + 1][0] - t_cur)
                else:
                    dur = max(0.034, end_time - t_cur)
                f.write(f"file '{fpath}'\n")
                f.write(f"duration {dur:.5f}\n")
            # FFmpeg concat quirk: repeat last file entry without duration
            f.write(f"file '{self._frames[-1][1]}'\n")

        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            concat_txt,
            "-vf",
            (
                f"fps={self.fps},"
                f"scale={self.width}:{self.height}:force_original_aspect_ratio=decrease,"
                f"pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2:color=#0D0E10,"
                "setsar=1,format=yuv420p"
            ),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "14",
            "-an",
        ]
        if target_duration is not None:
            cmd += ["-t", f"{target_duration:.4f}"]
        cmd.append(out_mp4)

        subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)

        if cleanup_frames:
            for _, fp in self._frames:
                try:
                    os.remove(fp)
                except OSError:
                    pass
            try:
                os.remove(concat_txt)
                os.rmdir(self._frame_dir)
            except OSError:
                pass

        return out_mp4

    def close(self):
        if self._cdp is not None:
            try:
                self._cdp.detach()
            except Exception:
                pass
            self._cdp = None
