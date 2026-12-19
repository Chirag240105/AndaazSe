"""Validation for the agent's JSON.

Plain Python, no external dependency, so it runs anywhere and costs nothing to
import in a Lambda.
"""

from __future__ import annotations

from typing import Any

from .ranges import is_range

REQUIRED_STEP_KEYS = ("step", "said", "start", "end")
MAX_STEPS = 14
MIN_STEPS = 3


def validate_steps(payload: Any, duration: float | None = None) -> list[str]:
    """Return a list of human-readable problems. Empty list means valid."""
    errors: list[str] = []

    if not isinstance(payload, dict):
        return ["payload is not an object"]
    steps = payload.get("steps")
    if not isinstance(steps, list):
        return ["'steps' is missing or is not a list"]
    if not steps:
        return ["'steps' is empty"]

    if len(steps) > MAX_STEPS:
        errors.append(f"too many steps ({len(steps)} > {MAX_STEPS})")

    seen: list[int] = []
    for index, raw in enumerate(steps, start=1):
        where = f"step[{index}]"
        if not isinstance(raw, dict):
            errors.append(f"{where} is not an object")
            continue
        for key in REQUIRED_STEP_KEYS:
            if key not in raw:
                errors.append(f"{where} is missing '{key}'")
        said = str(raw.get("said") or "").strip()
        if not said:
            errors.append(f"{where} has an empty 'said'")
        try:
            start = float(raw.get("start"))
            end = float(raw.get("end"))
        except (TypeError, ValueError):
            errors.append(f"{where} has non-numeric timings")
        else:
            if end < start:
                errors.append(f"{where} ends before it starts")
            if duration is not None and start > duration + 1:
                errors.append(f"{where} starts after the video ends")
        estimate = raw.get("estimate")
        if estimate is not None and not is_range(str(estimate)):
            errors.append(f"{where} estimate is not a range: {estimate!r}")
        confidence = raw.get("confidence")
        if confidence is not None and confidence not in ("high", "medium", "low"):
            errors.append(f"{where} has unknown confidence {confidence!r}")
        try:
            seen.append(int(raw.get("step") or index))
        except (TypeError, ValueError):
            errors.append(f"{where} has a non-integer step number")

    if seen and seen != sorted(seen):
        errors.append("steps are not in ascending order")
    return errors


def is_usable(payload: Any) -> bool:
    """Cheap gate before we spend a retry on validation."""
    if not isinstance(payload, dict):
        return False
    steps = payload.get("steps")
    return isinstance(steps, list) and MIN_STEPS <= len(steps) <= MAX_STEPS
