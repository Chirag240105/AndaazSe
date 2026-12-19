"""Range enforcement.

The product promise is that we never show a single number as if it were
measured. Models love to answer "2 tbsp", so this module rewrites any single
quantity into a symmetric range and tells the caller that it did.
"""

from __future__ import annotations

import re

# Units we recognise. Order matters: longer alternatives first.
_UNITS = (
    r"tablespoons?|tbsp|teaspoons?|tsp|grams?|gms?|gm|g|kilograms?|kgs?|kg"
    r"|millilitres?|milliliters?|ml|litres?|liters?|l|cups?|katori|katoris"
    r"|chammach|chamach|mutthi|pinch|bunch|pieces?|cloves?"
)

# "2 to 3", "2-3", "2 se 3", "2 – 3"
_RANGE_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:to|se|tak|–|—|-|~)\s*\d+(?:\.\d+)?", re.IGNORECASE)
_SINGLE_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(" + _UNITS + r")\b", re.IGNORECASE)

LOW_FACTOR = 0.75
HIGH_FACTOR = 1.25


def _fmt(value: float) -> str:
    """Format a number without a trailing .0 and without float noise."""
    rounded = round(value, 1)
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:g}"


def is_range(text: str | None) -> bool:
    """True when the text already expresses a range."""
    if not text:
        return False
    return bool(_RANGE_RE.search(text))


def ensure_range(text: str | None) -> tuple[str | None, bool]:
    """Return ``(text, rewritten)``.

    ``rewritten`` is True when the input was a single number (and has been
    widened), or when no quantity could be found at all. Callers downgrade
    confidence when it is True.
    """
    if not text or not str(text).strip():
        return text, True

    value = str(text).strip()

    if is_range(value):
        return value, False

    match = _SINGLE_RE.search(value)
    if not match:
        # Something qualitative like "ek mutthi" or "thoda sa": no number to
        # widen, so it stays as-is and the caller treats it as low confidence.
        return value, True

    number = float(match.group(1))
    unit = match.group(2)
    low, high = _fmt(number * LOW_FACTOR), _fmt(number * HIGH_FACTOR)
    widened = f"{value[: match.start()]}{low} to {high} {unit}{value[match.end():]}"
    return widened, True


def downgrade(confidence: str) -> str:
    """Drop one confidence level. high -> medium -> low -> low."""
    return {"high": "medium", "medium": "low"}.get(confidence, "low")
