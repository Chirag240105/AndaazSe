"""Domain models.

These dataclasses are the contract between the stages. If a field name changes
here it must change in docs/04-data-contracts.md in the same commit.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

from .ranges import downgrade, ensure_range

CONFIDENCE_LEVELS = ("high", "medium", "low")
JOB_STATUSES = ("QUEUED", "RUNNING", "COMPLETE", "FAILED")


def new_job_id() -> str:
    """Short, readable, collision-safe job id: j_8f2c1d."""
    return "j_" + uuid.uuid4().hex[:6]


def now_epoch() -> int:
    return int(time.time())


@dataclass
class RecipeStep:
    step: int
    said: str
    start: float
    end: float
    cue: str = ""
    confidence: str = "low"
    estimate: Optional[str] = None
    said_roman: Optional[str] = None
    andaaz_phrase: Optional[str] = None
    frame_key: Optional[str] = None
    verified: bool = False
    approved_by: Optional[str] = None
    low: Optional[float] = None
    high: Optional[float] = None
    unit: Optional[str] = None

    def __post_init__(self) -> None:
        if self.confidence not in CONFIDENCE_LEVELS:
            self.confidence = "low"

    def normalise(self) -> "RecipeStep":
        """Enforce the product rules on a step before it is stored."""
        if self.estimate:
            widened, rewritten = ensure_range(self.estimate)
            self.estimate = widened
            if rewritten:
                self.confidence = downgrade(self.confidence)
        if self.estimate:
            # The model can never verify its own work. Only a human write
            # (PATCH /jobs/{id}/steps/{n}) sets verified=true.
            self.verified = False
            self.approved_by = None
        if self.end < self.start:
            self.start, self.end = self.end, self.start
        return self

    @classmethod
    def from_agent(cls, raw: dict[str, Any], index: int) -> "RecipeStep":
        """Build a step from the model's JSON, tolerating missing keys."""
        return cls(
            step=int(raw.get("step") or index),
            said=str(raw.get("said") or "").strip(),
            start=float(raw.get("start") or 0.0),
            end=float(raw.get("end") or 0.0),
            cue=str(raw.get("cue") or "").strip(),
            confidence=str(raw.get("confidence") or "low").lower(),
            estimate=raw.get("estimate"),
            said_roman=raw.get("saidRoman") or raw.get("said_roman"),
            andaaz_phrase=raw.get("andaazPhrase") or raw.get("andaaz_phrase"),
            frame_key=raw.get("frameKey") or raw.get("frame_key"),
            verified=bool(raw.get("verified", False)),
            low=raw.get("low"),
            high=raw.get("high"),
            unit=raw.get("unit"),
        ).normalise()

    def to_api(self, frame_url: Optional[str] = None) -> dict[str, Any]:
        return {
            "step": self.step,
            "said": self.said,
            "saidRoman": self.said_roman or self.said,
            "estimate": self.estimate,
            "confidence": self.confidence,
            "cue": self.cue,
            "start": round(self.start, 2),
            "end": round(self.end, 2),
            "frameKey": self.frame_key,
            "frameUrl": frame_url,
            "andaazPhrase": self.andaaz_phrase,
            "verified": self.verified,
            "approvedBy": self.approved_by,
            "low": self.low,
            "high": self.high,
            "unit": self.unit,
        }

    def to_ddb(self, job_id: str) -> dict[str, Any]:
        item = {
            "PK": f"JOB#{job_id}",
            "SK": f"STEP#{self.step}",
            "jobId": job_id,
            **{k: v for k, v in asdict(self).items() if v is not None},
        }
        if not self.verified:
            item["GSI2PK"] = "UNVERIFIED"
            item["GSI2SK"] = f"{job_id}#{self.step}"
        return item


@dataclass
class Job:
    job_id: str
    dish_name: str = "Untitled dish"
    status: str = "QUEUED"
    stage: str = "QUEUED"
    s3_key: str = ""
    audio_key: Optional[str] = None
    transcript_key: Optional[str] = None
    failed_at: Optional[str] = None
    message: Optional[str] = None
    created_at: int = field(default_factory=now_epoch)
    updated_at: int = field(default_factory=now_epoch)
    steps: list[RecipeStep] = field(default_factory=list)

    def to_meta_item(self, ttl_days: int = 30) -> dict[str, Any]:
        return {
            "PK": f"JOB#{self.job_id}",
            "SK": "META",
            "jobId": self.job_id,
            "dishName": self.dish_name,
            "status": self.status,
            "stage": self.stage,
            "s3Key": self.s3_key,
            "audioKey": self.audio_key,
            "transcriptKey": self.transcript_key,
            "failedAt": self.failed_at,
            "message": self.message,
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
            "ttl": self.created_at + ttl_days * 86400,
            "GSI1PK": "RECENT",
            "GSI1SK": f"{self.created_at:011d}#{self.job_id}",
        }

    def to_api(self, video_url: Optional[str] = None) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "apiVersion": "1",
            "jobId": self.job_id,
            "dishName": self.dish_name,
            "status": self.status,
            "stage": self.stage,
            "elapsedSeconds": max(0, now_epoch() - self.created_at),
        }
        if self.status == "FAILED":
            payload["failedAt"] = self.failed_at
            payload["message"] = self.message
            payload["retryable"] = self.failed_at not in ("ASSEMBLE",)
            return payload
        if self.status == "COMPLETE":
            payload.update(
                {
                    "progress": 1.0,
                    "videoUrl": video_url,
                    "summary": {
                        "steps": len(self.steps),
                        "andaazPhrases": sum(1 for s in self.steps if s.andaaz_phrase),
                        "unverified": sum(1 for s in self.steps if not s.verified),
                        "language": "hi-IN",
                    },
                    "recipe": {
                        "title": self.dish_name,
                        "serves": "4",
                        "totalMinutes": max(1, round(sum(s.end - s.start for s in self.steps) / 60)),
                        "steps": [s.to_api() for s in self.steps],
                    },
                }
            )
            return payload
        payload["progress"] = _stage_progress(self.stage)
        return payload


_STAGE_PROGRESS = {
    "QUEUED": 0.05,
    "LISTENING": 0.25,
    "WATCHING": 0.55,
    "UNDERSTANDING": 0.75,
    "WRITING": 0.92,
    "DONE": 1.0,
}


def _stage_progress(stage: str) -> float:
    return _STAGE_PROGRESS.get(stage, 0.1)
