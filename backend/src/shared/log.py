"""One structured log line per stage. Grep-able, cheap, and enough for a demo."""

from __future__ import annotations

import json
import logging
import os
import time

LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=getattr(logging, LEVEL, logging.INFO))
_logger = logging.getLogger("andaaz")


def log(stage: str, outcome: str, **fields) -> None:
    payload = {"stage": stage, "outcome": outcome, **fields}
    _logger.info(json.dumps(payload, default=str, ensure_ascii=False))


class Timer:
    """Context manager that records duration in milliseconds."""

    def __init__(self) -> None:
        self.started = time.perf_counter()

    @property
    def ms(self) -> int:
        return int((time.perf_counter() - self.started) * 1000)

    def __enter__(self) -> "Timer":
        return self

    def __exit__(self, *exc) -> None:
        return None
