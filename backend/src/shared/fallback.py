"""The no-AI path.

If Bedrock is throttled, unavailable, or returns unusable JSON twice, we still
ship a recipe. Every step from here is confidence "low" and unverified, and the
recipe carries a banner telling the family to confirm with dadi.

This is a real degradation path, not a demo trick: it is why the demo cannot
fail on stage.
"""

from __future__ import annotations

import re
from typing import Iterable

# (pattern, fallback estimate, confidence)
LEXICON: list[tuple[re.Pattern, str, str]] = [
    (re.compile(r"thoda\s*sa|थोड़ा\s*सा|थोडा\s*सा", re.I), "a small amount, about 1 to 2 tsp", "low"),
    (re.compile(r"ek\s*mutthi|एक\s*मुट्ठी", re.I), "one fistful, about 30 to 50 g", "low"),
    (re.compile(r"ek\s*katori|एक\s*कटोरी", re.I), "one katori, about 100 to 150 ml", "medium"),
    (re.compile(r"ek\s*chammach|एक\s*चम्मच", re.I), "one spoon, about 5 to 8 ml", "medium"),
    (re.compile(r"rang\s*gehra|रंग\s*गहरा", re.I), "until the colour deepens, 2 to 4 minutes more", "low"),
    (re.compile(r"garam\s*ho(?:ne)?\s*tak|गरम\s*हो", re.I), "until hot, about 1 to 2 minutes", "low"),
    (re.compile(r"sona?\s*rang|सुनहरा|सुनहला", re.I), "until golden, 3 to 5 minutes", "low"),
    (re.compile(r"paani\s*sookh|पानी\s*सूख", re.I), "until the water dries up, 5 to 8 minutes", "low"),
    (re.compile(r"andaaza|अंदाज़ा", re.I), "by feel, adjust to taste", "low"),
]

PAUSE_SECONDS = 0.7
MIN_CHUNK_WORDS = 4


def split_segments(words: Iterable[dict], pause_seconds: float = PAUSE_SECONDS) -> list[dict]:
    """Group transcript words into segments at pauses.

    ``words`` is a list of {word, start, end}. Returns
    [{start, end, text, words: [...]}].
    """
    words = list(words)
    if not words:
        return []

    segments: list[dict] = []
    current: list[dict] = []

    def flush() -> None:
        if not current:
            return
        segments.append(
            {
                "start": float(current[0]["start"]),
                "end": float(current[-1]["end"]),
                "text": " ".join(str(w["word"]) for w in current).strip(),
                "words": list(current),
            }
        )
        current.clear()

    previous_end = None
    for word in words:
        if previous_end is not None and float(word["start"]) - previous_end > pause_seconds:
            flush()
        current.append(word)
        previous_end = float(word["end"])
    flush()
    return segments


def find_phrase(text: str) -> tuple[str, str, str] | None:
    """Return (matched phrase, estimate, confidence) or None."""
    for pattern, estimate, confidence in LEXICON:
        match = pattern.search(text)
        if match:
            return match.group(0), estimate, confidence
    return None


def fallback_steps(
    segments: list[dict],
    frame_keys: list[str] | None = None,
    frame_timestamps: list[float] | None = None,
) -> dict:
    """Build a steps payload from segments alone.

    Shaped exactly like the agent's output so the rest of the pipeline does not
    care which path produced it.
    """
    frame_keys = frame_keys or []
    frame_timestamps = frame_timestamps or []

    usable = [s for s in segments if len(str(s.get("text", "")).split()) >= MIN_CHUNK_WORDS]
    if not usable:
        usable = segments
    usable = usable[:12]

    steps = []
    for index, seg in enumerate(usable, start=1):
        text = str(seg.get("text", "")).strip()
        hit = find_phrase(text)
        steps.append(
            {
                "step": index,
                "said": text,
                "saidRoman": text,
                "start": round(float(seg.get("start", 0.0)), 2),
                "end": round(float(seg.get("end", 0.0)), 2),
                "andaazPhrase": hit[0] if hit else None,
                "estimate": hit[1] if hit else None,
                "confidence": hit[2] if hit else "low",
                "cue": _cue_for(text, hit),
                "frameKey": _nearest_frame(float(seg.get("start", 0.0)), frame_keys, frame_timestamps),
            }
        )
    return {"steps": steps, "source": "fallback", "promptVersion": "fallback-v1"}


def _cue_for(text: str, hit: tuple[str, str, str] | None) -> str:
    if hit and "rang" in hit[0]:
        return "look at the colour of the food in the pan"
    if hit:
        return f"look for the moment she says '{hit[0]}'"
    return "watch what her hands are doing"


def _nearest_frame(at: float, keys: list[str], timestamps: list[float]) -> str | None:
    if not keys or not timestamps:
        return None
    best = min(range(len(timestamps)), key=lambda i: abs(timestamps[i] - at))
    return keys[best] if best < len(keys) else None
