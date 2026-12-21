"""Lab4Net Video Studio v3 — Unified broadcast production engine."""

from .audio_master import MUSIC_BEDS, SFX_LIBRARY, SfxEvent, concat_voice_scenes, master_audio
from .compositor import compose_with_xfade
from .director import SceneDirector, inject_director
from .pronunciation import (
    find_phrase_time,
    map_alignment_to_words,
    prepare_narration,
    verify_no_phonetic_leaks,
)
from .tts import (
    BRADY_J_VOICE_ID,
    DEFAULT_MODEL_ID,
    build_srt_from_manifest,
    cue_time,
    probe_duration,
    synthesize_episode,
    synthesize_scene,
)

STUDIO_VERSION = "3.0.0-phase1"

__all__ = [
    "STUDIO_VERSION",
    "BRADY_J_VOICE_ID",
    "DEFAULT_MODEL_ID",
    "MUSIC_BEDS",
    "SFX_LIBRARY",
    "SfxEvent",
    "SceneDirector",
    "inject_director",
    "prepare_narration",
    "map_alignment_to_words",
    "find_phrase_time",
    "verify_no_phonetic_leaks",
    "synthesize_scene",
    "synthesize_episode",
    "cue_time",
    "probe_duration",
    "build_srt_from_manifest",
    "concat_voice_scenes",
    "master_audio",
    "compose_with_xfade",
]
