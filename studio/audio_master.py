"""Broadcast audio mastering for Lab4Net Studio v3.

Replaces pure-Python sine waves with:
1. Permanent Lab4Net ElevenLabs ambient music beds (seamless loops)
2. Real studio foley & UI micro-SFX (mechanical typing bursts, camera whooshes,
   callout pops, cable cuts, alert pulses, sonar pings, Grade S sting)
3. FFmpeg ``sidechaincompress`` auto-ducking under Brady J's polished voice stem
4. Broadcast loudness normalization to ``-14 LUFS`` (TP -1.5 dBTP, LRA 9).
"""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from typing import Sequence

STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_ASSETS_DIR = os.path.join(STUDIO_DIR, "assets", "audio")
SAMPLE_RATE = 48000

MUSIC_BEDS = {
    "lesson_focus": os.path.join(AUDIO_ASSETS_DIR, "music", "bed_lesson_focus.mp3"),
    "breakout_tension": os.path.join(AUDIO_ASSETS_DIR, "music", "bed_breakout_tension.mp3"),
    "shorts_energy": os.path.join(AUDIO_ASSETS_DIR, "music", "bed_shorts_energy.mp3"),
}

SFX_LIBRARY = {
    "key_type": os.path.join(AUDIO_ASSETS_DIR, "sfx", "key_type_loop.mp3"),
    "key_enter": os.path.join(AUDIO_ASSETS_DIR, "sfx", "key_enter.mp3"),
    "whoosh_cam": os.path.join(AUDIO_ASSETS_DIR, "sfx", "whoosh_cam.mp3"),
    "pop_callout": os.path.join(AUDIO_ASSETS_DIR, "sfx", "pop_callout.mp3"),
    "alert_fail": os.path.join(AUDIO_ASSETS_DIR, "sfx", "alert_fail.mp3"),
    "cable_cut": os.path.join(AUDIO_ASSETS_DIR, "sfx", "cable_cut.mp3"),
    "ping_ok": os.path.join(AUDIO_ASSETS_DIR, "sfx", "ping_ok.mp3"),
    "link_up": os.path.join(AUDIO_ASSETS_DIR, "sfx", "link_up.mp3"),
    "grade_s": os.path.join(AUDIO_ASSETS_DIR, "sfx", "grade_s.mp3"),
    "trap_tick": os.path.join(AUDIO_ASSETS_DIR, "sfx", "trap_tick.mp3"),
}

# Tuned default relative gains (dB) so SFX feel tactile & crisp without fighting Brady J
DEFAULT_SFX_GAIN_DB = {
    "key_type": -21.0,
    "key_enter": -16.0,
    "whoosh_cam": -15.5,
    "pop_callout": -14.0,
    "alert_fail": -11.5,
    "cable_cut": -11.5,
    "ping_ok": -11.0,
    "link_up": -10.5,
    "grade_s": -9.5,
    "trap_tick": -13.0,
}


@dataclass(frozen=True)
class SfxEvent:
    time_sec: float
    name: str
    gain_db: float | None = None
    duration_sec: float | None = None  # Optional trim (e.g., key_type typing burst)


def concat_voice_scenes(manifest: Sequence[dict], out_wav: str) -> float:
    """Concatenate per-scene 48kHz stereo WAVs into a single voice master stem."""
    list_path = out_wav + ".concat.txt"
    with open(list_path, "w", encoding="utf-8") as f:
        for sc in manifest:
            f.write(f"file '{sc['wav']}'\n")
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            list_path,
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            out_wav,
        ],
        check=True,
        stderr=subprocess.DEVNULL,
    )
    os.remove(list_path)
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            out_wav,
        ],
        text=True,
    ).strip()
    return float(out)


def _render_sfx_bus(events: Sequence[SfxEvent], total_dur: float, out_wav: str) -> bool:
    """Render all scheduled SFX events onto a single aligned 48kHz stereo WAV bus."""
    valid = [e for e in events if e.name in SFX_LIBRARY and 0.0 <= e.time_sec < total_dur]
    if not valid:
        return False

    # Render in chunks of <= 28 inputs so FFmpeg filtergraph stays fast & clean
    chunk_size = 28
    chunk_wavs: list[str] = []

    for ci in range(0, len(valid), chunk_size):
        batch = valid[ci : ci + chunk_size]
        chunk_out = f"{out_wav}.part{ci}.wav" if len(valid) > chunk_size else out_wav
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"anullsrc=r={SAMPLE_RATE}:cl=stereo:d={total_dur:.4f}",
        ]
        filters: list[str] = []
        mix_labels = ["[0:a]"]

        for bi, ev in enumerate(batch, start=1):
            src = SFX_LIBRARY[ev.name]
            if ev.name == "key_type" and ev.duration_sec and ev.duration_sec > 3.5:
                cmd += ["-stream_loop", "-1", "-i", src]
            else:
                cmd += ["-i", src]
            gain = ev.gain_db if ev.gain_db is not None else DEFAULT_SFX_GAIN_DB.get(ev.name, -12.0)
            delay_ms = int(round(ev.time_sec * 1000))

            chain = [f"aresample={SAMPLE_RATE}", "aformat=channel_layouts=stereo"]
            if ev.duration_sec is not None:
                d = max(0.08, float(ev.duration_sec))
                fade_d = min(0.06, d * 0.25)
                chain.append(f"atrim=0:{d:.4f}")
                chain.append(f"afade=t=out:st={max(0.0, d - fade_d):.4f}:d={fade_d:.4f}")
            chain.append(f"volume={gain:.2f}dB")
            chain.append(f"adelay={delay_ms}|{delay_ms}")
            lbl = f"[s{bi}]"
            filters.append(f"[{bi}:a]" + ",".join(chain) + lbl)
            mix_labels.append(lbl)

        filters.append(
            "".join(mix_labels)
            + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0:dropout_transition=0,"
            + f"atrim=0:{total_dur:.4f}[sfx]"
        )
        cmd += [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[sfx]",
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            chunk_out,
        ]
        subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)
        chunk_wavs.append(chunk_out)

    if len(chunk_wavs) > 1:
        cmd = ["ffmpeg", "-y"]
        for cw in chunk_wavs:
            cmd += ["-i", cw]
        labels = "".join(f"[{i}:a]" for i in range(len(chunk_wavs)))
        cmd += [
            "-filter_complex",
            f"{labels}amix=inputs={len(chunk_wavs)}:duration=first:normalize=0[out]",
            "-map",
            "[out]",
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            out_wav,
        ]
        subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)
        for cw in chunk_wavs:
            os.remove(cw)
    return True


def master_audio(
    voice_wav: str,
    total_dur: float,
    out_m4a: str,
    *,
    music_mood: str = "lesson_focus",
    music_gain_db: float = -16.5,
    sfx_events: Sequence[SfxEvent] = (),
    duck_threshold: float = 0.025,
    duck_ratio: float = 4.2,
    duck_attack_ms: float = 35.0,
    duck_release_ms: float = 360.0,
    target_lufs: float = -14.0,
) -> str:
    """Mix voice + sidechain-ducked ambient music bed + SFX bus -> -14 LUFS AAC 192k."""
    bed_path = MUSIC_BEDS.get(music_mood, music_mood)
    if not os.path.exists(bed_path):
        raise FileNotFoundError(f"Music bed not found: {bed_path}")

    sfx_wav = out_m4a + ".sfx.wav"
    has_sfx = _render_sfx_bus(sfx_events, total_dur, sfx_wav)

    fade_in = min(1.4, total_dur * 0.12)
    fade_out = min(2.0, total_dur * 0.15)
    fade_out_st = max(0.0, total_dur - fade_out)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        voice_wav,
        "-stream_loop",
        "-1",
        "-i",
        bed_path,
    ]
    if has_sfx:
        cmd += ["-i", sfx_wav]

    # Voice polish -> split for mix + sidechain detector
    # Music bed -> trimmed, gently low-passed so vocals own 2-6kHz presence, faded, then sidechain-ducked by voice
    fg = [
        (
            f"[0:a]aresample={SAMPLE_RATE},aformat=channel_layouts=stereo,"
            "highpass=f=82,equalizer=f=3100:t=q:w=1.4:g=1.8,"
            "acompressor=threshold=-20dB:ratio=2.3:attack=10:release=120:makeup=2.5,"
            "asplit=2[v_mix][v_sc]"
        ),
        (
            f"[1:a]aresample={SAMPLE_RATE},aformat=channel_layouts=stereo,"
            f"atrim=0:{total_dur:.4f},asetpts=PTS-STARTPTS,"
            "lowpass=f=3400,highpass=f=55,"
            f"volume={music_gain_db:.2f}dB,"
            f"afade=t=in:st=0:d={fade_in:.3f},"
            f"afade=t=out:st={fade_out_st:.3f}:d={fade_out:.3f}[bed_raw]"
        ),
        (
            f"[bed_raw][v_sc]sidechaincompress=threshold={duck_threshold}:ratio={duck_ratio}:"
            f"attack={duck_attack_ms}:release={duck_release_ms}:makeup=1[bed_duck]"
        ),
    ]

    if has_sfx:
        fg.append(
            "[v_mix][bed_duck][2:a]amix=inputs=3:duration=first:normalize=0:dropout_transition=2,"
            f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=9[out]"
        )
    else:
        fg.append(
            "[v_mix][bed_duck]amix=inputs=2:duration=first:normalize=0:dropout_transition=2,"
            f"loudnorm=I={target_lufs:.1f}:TP=-1.5:LRA=9[out]"
        )

    cmd += [
        "-filter_complex",
        ";".join(fg),
        "-map",
        "[out]",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-ar",
        str(SAMPLE_RATE),
        "-ac",
        "2",
        "-t",
        f"{total_dur:.4f}",
        out_m4a,
    ]
    subprocess.run(cmd, check=True, stderr=subprocess.DEVNULL)

    if has_sfx and os.path.exists(sfx_wav):
        os.remove(sfx_wav)
    return out_m4a
