"""ElevenLabs v4 timestamped narration engine & exact-word SRT builder for Lab4Net Studio v3."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from typing import Sequence

from .pronunciation import (
    find_phrase_time,
    map_alignment_to_words,
    prepare_narration,
    verify_no_phonetic_leaks,
)

BRADY_J_VOICE_ID = "eVbXsk380msCd98VvvmQ"
DEFAULT_MODEL_ID = "eleven_v4"
SAMPLE_RATE = 48000


def probe_duration(path: str) -> float:
    out = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            path,
        ],
        text=True,
    ).strip()
    return float(out)


def _get_api_key() -> str:
    key = os.environ.get("ELEVENLABS_RAW_KEY")
    if not key:
        raise RuntimeError(
            "ELEVENLABS_RAW_KEY environment variable is required for ElevenLabs v4 synthesis."
        )
    return key


def synthesize_scene(
    scene: dict,
    audio_dir: str,
    *,
    voice_id: str = BRADY_J_VOICE_ID,
    model_id: str = DEFAULT_MODEL_ID,
    voice_settings: dict | None = None,
    force: bool = False,
) -> dict:
    """Synthesize one narration scene with ElevenLabs v4 ``/with-timestamps``.

    Caches by SHA-256 hash so unchanged scenes do not re-spend credits.
    Returns manifest metadata including exact word-level timestamps shifted by ``lead``.
    """
    os.makedirs(audio_dir, exist_ok=True)
    sid = scene["id"]
    lead = float(scene.get("lead", 0.25))
    tail = float(scene.get("tail", 0.50))
    overrides = scene.get("pronunciation_overrides", ())

    spoken_text, clean_display, spans = prepare_narration(scene["text"], overrides=overrides)

    cache_key = hashlib.sha256(
        json.dumps(
            {
                "voice_id": voice_id,
                "model_id": model_id,
                "spoken_text": spoken_text,
                "clean_display": clean_display,
                "lead": lead,
                "tail": tail,
                "voice_settings": voice_settings or {},
            },
            sort_keys=True,
        ).encode()
    ).hexdigest()[:16]

    mp3_path = os.path.join(audio_dir, f"{sid}.mp3")
    wav_path = os.path.join(audio_dir, f"{sid}.wav")
    meta_path = os.path.join(audio_dir, f"{sid}.meta.json")

    if not force and os.path.exists(meta_path) and os.path.exists(wav_path):
        with open(meta_path, encoding="utf-8") as f:
            cached = json.load(f)
        if cached.get("cache_key") == cache_key:
            return cached

    payload: dict = {
        "text": spoken_text,
        "model_id": model_id,
        "output_format": "mp3_44100_128",
    }
    if voice_settings:
        payload["voice_settings"] = voice_settings

    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "xi-api-key": _get_api_key(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"ElevenLabs v4 error ({exc.code}) on scene '{sid}': {detail}") from exc

    audio_bytes = base64.b64decode(data["audio_base64"])
    with open(mp3_path, "wb") as f:
        f.write(audio_bytes)

    raw_dur = probe_duration(mp3_path)
    total_dur = raw_dur + lead + tail

    # Convert to uncompressed 48kHz stereo WAV with exact lead/tail padding.
    # Never speed up or pitch-shift Brady J.
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            mp3_path,
            "-af",
            f"adelay={int(round(lead * 1000))}|{int(round(lead * 1000))},apad=pad_dur={tail:.4f},aresample={SAMPLE_RATE}",
            "-ac",
            "2",
            "-ar",
            str(SAMPLE_RATE),
            "-t",
            f"{total_dur:.4f}",
            wav_path,
        ],
        check=True,
        stderr=subprocess.DEVNULL,
    )

    alignment = data.get("alignment") or data.get("normalized_alignment") or {}
    words = map_alignment_to_words(spans, alignment, time_offset=lead)

    # Guard against phonetic leaks immediately at synthesis time
    leaks = verify_no_phonetic_leaks(" ".join(w["word"] for w in words))
    if leaks:
        raise ValueError(f"Phonetic/tag leak detected in display words for '{sid}': {leaks}")

    meta = {
        "id": sid,
        "kind": scene.get("kind", "live"),
        "cache_key": cache_key,
        "lead": lead,
        "tail": tail,
        "raw_duration": round(raw_dur, 4),
        "duration": round(probe_duration(wav_path), 4),
        "display_text": clean_display,
        "spoken_text": spoken_text,
        "mp3": mp3_path,
        "wav": wav_path,
        "words": words,
    }
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    return meta


def synthesize_episode(
    scenes: Sequence[dict],
    build_dir: str,
    *,
    voice_id: str = BRADY_J_VOICE_ID,
    model_id: str = DEFAULT_MODEL_ID,
    voice_settings: dict | None = None,
    force: bool = False,
) -> list[dict]:
    """Synthesize all scenes and save ``manifest.json`` with global timeline offsets."""
    audio_dir = os.path.join(build_dir, "audio")
    os.makedirs(audio_dir, exist_ok=True)
    manifest: list[dict] = []
    cursor = 0.0
    for sc in scenes:
        item = synthesize_scene(
            sc,
            audio_dir,
            voice_id=voice_id,
            model_id=model_id,
            voice_settings=voice_settings,
            force=force,
        )
        item["offset"] = round(cursor, 4)
        cursor += item["duration"]
        manifest.append(item)

    with open(os.path.join(build_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    return manifest


def cue_time(scene_meta: dict, phrase: str, occurrence: int = 1, offset: float = 0.0, fallback: float | None = None) -> float:
    """Return exact local timestamp (seconds) inside a scene when Brady speaks ``phrase``."""
    t = find_phrase_time(scene_meta.get("words", []), phrase, occurrence=occurrence)
    if t is None:
        if fallback is not None:
            return max(0.0, fallback + offset)
        raise KeyError(f"Phrase '{phrase}' (occ={occurrence}) not found in scene '{scene_meta['id']}'")
    return max(0.0, round(t + offset, 4))


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_srt_from_manifest(
    manifest: Sequence[dict],
    out_srt: str,
    *,
    max_words: int = 10,
    max_chars: int = 48,
) -> int:
    """Build frame-accurate .srt captions snapped to ElevenLabs word timestamps."""
    entries: list[str] = []
    idx = 1

    for sc in manifest:
        off = float(sc.get("offset", 0.0))
        words = sc.get("words") or []
        if not words:
            continue

        group: list[dict] = []

        def _flush(g: list[dict]):
            nonlocal idx
            if not g:
                return
            st = off + float(g[0]["start"])
            en = off + float(g[-1]["end"])
            # Keep caption readable for at least 0.65s without colliding with next scene
            en = max(en, st + 0.65)
            text = " ".join(w["word"] for w in g)
            entries.append(f"{idx}\n{_fmt_srt_time(st)} --> {_fmt_srt_time(en)}\n{text}\n")
            idx += 1

        for w in words:
            proposed = group + [w]
            proposed_len = sum(len(x["word"]) for x in proposed) + max(0, len(proposed) - 1)
            gap = (w["start"] - group[-1]["end"]) if group else 0.0

            if group and (len(proposed) > max_words or proposed_len > max_chars or gap > 0.55):
                _flush(group)
                group = [w]
            else:
                group.append(w)

            # Flush cleanly at sentence boundaries
            if re.search(r"[.!?]$", w["word"]) and len(group) >= 3:
                _flush(group)
                group = []

        _flush(group)

    srt_content = "\n".join(entries)
    leaks = verify_no_phonetic_leaks(srt_content)
    if leaks:
        raise ValueError(f"Phonetic/tag leak detected in generated SRT: {leaks}")

    with open(out_srt, "w", encoding="utf-8") as f:
        f.write(srt_content)
    return idx - 1
