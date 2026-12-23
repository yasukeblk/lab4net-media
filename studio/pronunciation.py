"""CCNA pronunciation normalizer & exact alignment mapper for Lab4Net Studio v3.

Takes clean CCNA display text (optionally containing ElevenLabs v4 inline audio
tags like ``[curious]`` or ``[excited]``) and produces:

1. ``spoken_text`` — safe, natural text for ElevenLabs ``eleven_v4`` so interface
   indices (``G0/1`` -> ``G zero slash one``), multi-digit IP octets (``.254`` ->
   ``dot two five four``), domains (``lab4net.com`` -> ``Lab4Net dot com``), and
   CLI flags (``ipconfig /renew`` -> ``ipconfig slash renew``) are always spoken
   accurately without ever saying "O slash one" or "two hundred fifty-four".
2. ``spans`` — reversible character offsets mapping every spoken span back to
   its exact clean CCNA display text (with audio tags stripped), so ElevenLabs
   ``/with-timestamps`` character timings map 1:1 onto clean display words for
   SRT captions, kinetic Shorts captions, and word-triggered live UI cues.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

DIGIT_WORDS = {
    "0": "zero",
    "1": "one",
    "2": "two",
    "3": "three",
    "4": "four",
    "5": "five",
    "6": "six",
    "7": "seven",
    "8": "eight",
    "9": "nine",
}

AUDIO_TAG_RE = re.compile(r"\[[A-Za-z][A-Za-z0-9 _-]{1,32}\]")


@dataclass(frozen=True)
class TextSpan:
    display: str
    spoken: str
    spoken_start: int
    spoken_end: int
    is_tag: bool = False


def _digits_spoken(num_str: str) -> str:
    """Spell multi-digit octets/indices digit-by-digit ('254' -> 'two five four')."""
    return " ".join(DIGIT_WORDS[c] for c in num_str if c in DIGIT_WORDS)


def _iface_spoken(m: re.Match) -> str:
    prefix = m.group(1)
    nums = m.group(2)  # e.g. "0/1" or "0/0/1"
    pl = prefix.lower()
    if pl in ("gigabitethernet", "gig"):
        head = "Gigabit Ethernet"
    elif pl in ("gi", "g"):
        head = "G"
    elif pl in ("fastethernet", "fast"):
        head = "Fast Ethernet"
    elif pl in ("fa", "f"):
        head = "F"
    elif pl in ("serial", "se", "s"):
        head = "serial"
    elif pl in ("loopback", "lo"):
        head = "loopback"
    elif pl in ("port-channel", "po"):
        head = "port-channel"
    else:
        head = prefix
    parts = [" ".join(DIGIT_WORDS[ch] for ch in seg) for seg in nums.split("/")]
    return f"{head} " + " slash ".join(parts)


def _ipv4_spoken(m: re.Match) -> str:
    ip = m.group(1)
    cidr = m.group(2) or ""
    octets = [_digits_spoken(o) for o in ip.split(".")]
    out = " dot ".join(octets)
    if cidr:
        out += f" slash {cidr[1:]}"
    return out


def _partial_octet_spoken(m: re.Match) -> str:
    # e.g. ".254" or ".10" or ".1.10"
    segs = m.group(0).lstrip(".").split(".")
    return "dot " + " dot ".join(_digits_spoken(s) for s in segs)


# Ordered regex rules applied to non-tag text chunks.
# Longer / more specific patterns MUST appear before shorter ones.
RULES: list[tuple[re.Pattern, object]] = [
    # 1. Domain & version strings
    (re.compile(r"\blab4net\.com\b", re.IGNORECASE), lambda m: "Lab4Net dot com"),
    (re.compile(r"\bv2\.0\b", re.IGNORECASE), lambda m: "version two point zero"),
    (re.compile(r"\bv1\.1\b", re.IGNORECASE), lambda m: "version one point one"),
    (re.compile(r"\b802\.1Q\b", re.IGNORECASE), lambda m: "eight oh two dot one Q"),
    (re.compile(r"\b802\.1X\b", re.IGNORECASE), lambda m: "eight oh two dot one X"),
    (re.compile(r"\b802\.11\b"), lambda m: "eight oh two dot eleven"),
    (re.compile(r"\b802\.3\b"), lambda m: "eight oh two dot three"),
    (re.compile(r"\bCSMA/CD\b", re.IGNORECASE), lambda m: "C S M A C D"),
    (re.compile(r"\bSingle-Area\s+OSPF\b"), lambda m: "Single Area OSPF"),
    (re.compile(r"\bOSPFv3\b"), lambda m: "OSPF version three"),
    (re.compile(r"\bDROTHER(s)?\b", re.IGNORECASE), lambda m: f"D R other{m.group(1) or ''}"),
    (re.compile(r"\bPVST\+", re.IGNORECASE), lambda m: "PVST plus"),
    # 2. Full IPv4 (optional /CIDR) — must precede partial octet rule
    (re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})(/\d{1,2})?\b"), _ipv4_spoken),
    # 3. Partial octets like .254, .10, .1.10 (preceded by start/space/paren)
    (re.compile(r"(?<![A-Za-z0-9/])\.\d{1,3}(?:\.\d{1,3})*\b"), _partial_octet_spoken),
    # 4. Cisco IOS interfaces (Gi0/1, G0/0, Fa0/1, GigabitEthernet0/1, Se0/0/0)
    (
        re.compile(
            r"\b(GigabitEthernet|FastEthernet|Gig|Fast|Serial|Gi|Fa|Se|G|F|S)(\d+(?:/\d+)+)\b"
        ),
        _iface_spoken,
    ),
    # 5. Loopback / Port-Channel shorthand (Lo0, Po1)
    (re.compile(r"\b(Lo)(\d+)\b"), lambda m: f"loopback {_digits_spoken(m.group(2))}"),
    (re.compile(r"\b(Po)(\d+)\b"), lambda m: f"port-channel {m.group(2)}"),
    # 5b. Natural spoken device names (R1 -> Router 1, SW1 -> Switch 1, etc.; preserves R1/SW1 in captions!)
    (re.compile(r"\bDSW(\d+)('s)?\b"), lambda m: f"Distribution Switch {m.group(1)}{m.group(2) or ''}"),
    (re.compile(r"\bASW(\d+)('s)?\b"), lambda m: f"Access Switch {m.group(1)}{m.group(2) or ''}"),
    (re.compile(r"\bMLS(\d+)('s)?\b"), lambda m: f"Multilayer Switch {m.group(1)}{m.group(2) or ''}"),
    (re.compile(r"\bSW(\d+)('s)?\b"), lambda m: f"Switch {m.group(1)}{m.group(2) or ''}"),
    (re.compile(r"\bFW(\d+)('s)?\b"), lambda m: f"Firewall {m.group(1)}{m.group(2) or ''}"),
    (re.compile(r"\bAP(\d+)('s)?\b"), lambda m: f"Access Point {m.group(1)}{m.group(2) or ''}"),
    (re.compile(r"\bR(\d+)('s)?\b"), lambda m: f"Router {m.group(1)}{m.group(2) or ''}"),
    # 6. CLI slash flags & Cisco status tokens
    (re.compile(r"\bipconfig\s+/(renew|release|all|flushdns)\b", re.IGNORECASE),
     lambda m: f"ipconfig slash {m.group(1).lower()}"),
    (re.compile(r"\bup/up\b", re.IGNORECASE), lambda m: "up up"),
    (re.compile(r"\bup/down\b", re.IGNORECASE), lambda m: "up down"),
    (re.compile(r"\bdown/down\b", re.IGNORECASE), lambda m: "down down"),
    (re.compile(r"\ba-full\b"), lambda m: "A dash full"),
    (re.compile(r"\ba-half\b"), lambda m: "A dash half"),
    (re.compile(r"\ba-1000\b"), lambda m: "A dash one thousand"),
    (re.compile(r"\ba-100\b"), lambda m: "A dash one hundred"),
    (re.compile(r"\ba-10\b"), lambda m: "A dash ten"),
    (re.compile(r"(?<!\w)a-(?!\w)"), lambda m: "A dash"),
    (re.compile(r"\bS\*(?!\w)"), lambda m: "S star"),
    (re.compile(r"\bO\*E2\b"), lambda m: "O star E two"),
    (re.compile(r"\bO\*E1\b"), lambda m: "O star E one"),
    # 7. CIDR standalone like /24, /30
    (re.compile(r"(?<!\w)/(\d{1,2})\b"), lambda m: f"slash {m.group(1)}"),
]


def _normalize_chunk(text: str, extra_rules: Sequence[tuple[str, str]] = ()) -> list[tuple[str, str]]:
    """Return list of (display, spoken) pairs covering ``text`` in exact order."""
    # Find all non-overlapping matches prioritizing earlier start, then longer match.
    compiled_extra = [
        (re.compile(re.escape(old)), (lambda _new: (lambda m: _new))(new))
        for old, new in extra_rules
    ]
    all_rules = compiled_extra + RULES

    candidates: list[tuple[int, int, str, str]] = []
    for rx, fn in all_rules:
        for m in rx.finditer(text):
            candidates.append((m.start(), m.end(), m.group(0), fn(m)))

    candidates.sort(key=lambda c: (c[0], -(c[1] - c[0])))
    chosen: list[tuple[int, int, str, str]] = []
    cursor = 0
    for st, en, disp, spok in candidates:
        if st >= cursor:
            chosen.append((st, en, disp, spok))
            cursor = en

    out: list[tuple[str, str]] = []
    pos = 0
    for st, en, disp, spok in chosen:
        if st > pos:
            plain = text[pos:st]
            out.append((plain, plain))
        out.append((disp, spok))
        pos = en
    if pos < len(text):
        tail = text[pos:]
        out.append((tail, tail))
    return out


def prepare_narration(
    display_script: str,
    overrides: Sequence[tuple[str, str]] = (),
) -> tuple[str, str, list[TextSpan]]:
    """Convert clean CCNA script (with optional ``[tag]`` cues) into spoken text + span map.

    Returns:
        ``(spoken_text, clean_display_text, spans)``
    """
    spans: list[TextSpan] = []
    spoken_parts: list[str] = []
    display_parts: list[str] = []
    spoken_cursor = 0

    pos = 0
    for tm in AUDIO_TAG_RE.finditer(display_script):
        if tm.start() > pos:
            for disp, spok in _normalize_chunk(display_script[pos:tm.start()], overrides):
                spans.append(TextSpan(disp, spok, spoken_cursor, spoken_cursor + len(spok), False))
                spoken_parts.append(spok)
                display_parts.append(disp)
                spoken_cursor += len(spok)
        tag = tm.group(0)
        # Keep trailing single space after tag attached to tag so display doesn't double-space
        end_idx = tm.end()
        if end_idx < len(display_script) and display_script[end_idx] == " ":
            tag_with_sp = tag + " "
            end_idx += 1
        else:
            tag_with_sp = tag
        spans.append(TextSpan("", tag_with_sp, spoken_cursor, spoken_cursor + len(tag_with_sp), True))
        spoken_parts.append(tag_with_sp)
        spoken_cursor += len(tag_with_sp)
        pos = end_idx

    if pos < len(display_script):
        for disp, spok in _normalize_chunk(display_script[pos:], overrides):
            spans.append(TextSpan(disp, spok, spoken_cursor, spoken_cursor + len(spok), False))
            spoken_parts.append(spok)
            display_parts.append(disp)
            spoken_cursor += len(spok)

    spoken_text = "".join(spoken_parts)
    clean_display = re.sub(r"\s{2,}", " ", "".join(display_parts)).strip()
    return spoken_text, clean_display, spans


def map_alignment_to_words(
    spans: Sequence[TextSpan],
    alignment: dict,
    time_offset: float = 0.0,
) -> list[dict]:
    """Map ElevenLabs character-level alignment onto clean CCNA display words.

    Returns list of ``{"word": str, "start": float, "end": float}`` with zero
    audio tags and zero phonetic spellings leaked.
    """
    chars: list[str] = alignment.get("characters") or []
    starts: list[float] = alignment.get("character_start_times_seconds") or []
    ends: list[float] = alignment.get("character_end_times_seconds") or []
    n = min(len(chars), len(starts), len(ends))
    if n == 0:
        return []

    def _span_time(s_idx: int, e_idx: int) -> tuple[float, float] | None:
        lo = max(0, min(s_idx, n - 1))
        hi = max(lo, min(e_idx - 1, n - 1))
        # Trim leading/trailing whitespace indices inside [lo, hi]
        while lo < hi and chars[lo].isspace():
            lo += 1
        while hi > lo and chars[hi].isspace():
            hi -= 1
        if lo >= n or hi >= n:
            return None
        return (round(starts[lo] + time_offset, 4), round(ends[hi] + time_offset, 4))

    words: list[dict] = []
    for sp in spans:
        if sp.is_tag or not sp.display:
            continue
        # If this span was rewritten (e.g. G0/1 -> "G zero slash one", or "ipconfig /renew")
        if sp.display != sp.spoken:
            # Split multi-word display tokens (like "ipconfig /renew") proportionally across spoken span
            disp_words = [w for w in sp.display.split() if w]
            t = _span_time(sp.spoken_start, sp.spoken_end)
            if not t or not disp_words:
                continue
            st, en = t
            if len(disp_words) == 1:
                words.append({"word": disp_words[0], "start": st, "end": en})
            else:
                tot = sum(len(w) for w in disp_words)
                cur = st
                span_dur = max(0.05, en - st)
                for dw in disp_words:
                    wdur = span_dur * (len(dw) / tot)
                    words.append({"word": dw, "start": round(cur, 4), "end": round(cur + wdur, 4)})
                    cur += wdur
        else:
            # Plain 1:1 text span — extract each whitespace-delimited token directly!
            for wm in re.finditer(r"\S+", sp.display):
                s_i = sp.spoken_start + wm.start()
                e_i = sp.spoken_start + wm.end()
                t = _span_time(s_i, e_i)
                if t:
                    words.append({"word": wm.group(0), "start": t[0], "end": t[1]})

    # Merge stray punctuation-only tokens onto preceding word if any
    merged: list[dict] = []
    for w in words:
        if merged and re.fullmatch(r"[,.;:!?—–-]+", w["word"]) and w["word"] not in ("—", "–"):
            merged[-1]["word"] += w["word"]
            merged[-1]["end"] = max(merged[-1]["end"], w["end"])
        else:
            merged.append(w)
    return merged


def find_phrase_time(words: Sequence[dict], phrase: str, occurrence: int = 1) -> float | None:
    """Find the exact start time (seconds) of a spoken word or multi-word phrase."""
    target = [re.sub(r"[^a-z0-9./:-]+", "", p.lower()).rstrip(".") for p in phrase.split() if p.strip()]
    if not target:
        return None
    norm = [re.sub(r"[^a-z0-9./:-]+", "", w["word"].lower()).rstrip(".") for w in words]
    found = 0
    k = len(target)
    for i in range(len(norm) - k + 1):
        if norm[i : i + k] == target:
            found += 1
            if found == occurrence:
                return float(words[i]["start"])
    return None


def verify_no_phonetic_leaks(text: str) -> list[str]:
    """Return list of suspicious phonetic strings that should never appear in captions."""
    bad_patterns = [
        r"\bLab4Net dot com\b",
        r"\bzero slash zero\b",
        r"\bzero slash one\b",
        r"\bzero slash two\b",
        r"\bdot two five four\b",
        r"\bdot two five five\b",
        r"\bslash renew\b",
        r"\bslash release\b",
        r"\bA dash full\b",
        r"\bS star\b",
        r"\bD R other\b",
        r"\[(?:curious|excited|serious|whispers|sighs|pause|calm)\]",
    ]
    hits = []
    for pat in bad_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            hits.append(m.group(0))
    return hits
