"""Stage 6 — agent_steps. THE AI STAGE. Fully implemented reference Lambda.

Read this file to understand the whole project. Everything else is plumbing.

Two passes, on purpose:

  Pass 1 (text, cheap)  transcript segments -> ordered steps + andaaz phrases
  Pass 2 (vision, targeted) the frames around each phrase -> a range, a cue,
                        a confidence, and the reasoning that produced them

Then: validate, retry once, and if anything is still wrong, fall back to the
deterministic parser so the pipeline never produces nothing.

Contract:
  in : {jobId, transcriptKey, frameKeys[], frameTimestamps[], videoDurationSec, ...}
  out: {..., steps[], modelId, promptVersion, usedFallback}
"""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.fallback import fallback_steps  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.models import RecipeStep  # noqa: E402
from shared.prompts import (  # noqa: E402
    REPAIR_PROMPT,
    SEGMENT_PROMPT_VERSION,
    SEGMENT_SYSTEM_V3,
    VISION_PROMPT_VERSION,
    VISION_SYSTEM_V2,
    segment_user_prompt,
    vision_user_prompt,
)
from shared.s3keys import artifacts_bucket  # noqa: E402
from shared.schemas import validate_steps  # noqa: E402

MAX_ANDAZ_PHRASES = int(os.environ.get("MAX_ANDAZ_PHRASES", "12"))
FRAME_WINDOW_BEFORE = 4.0
FRAME_WINDOW_AFTER = 4.0
MAX_FRAMES_PER_PHRASE = 4

_bedrock = None


def _client():
    global _bedrock
    if _bedrock is None:
        _bedrock = boto3.client("bedrock-runtime")
    return _bedrock


# --------------------------------------------------------------------------
# Bedrock plumbing
# --------------------------------------------------------------------------
def converse(model_id: str, system: str, content: list[dict], max_tokens: int = 3000) -> str:
    """One Bedrock Converse call. Returns the text of the first content block."""
    response = _client().converse(
        modelId=model_id,
        system=[{"text": system}],
        messages=[{"role": "user", "content": content}],
        inferenceConfig={"maxTokens": max_tokens, "temperature": 0.2},
    )
    blocks = response["output"]["message"]["content"]
    return "".join(block.get("text", "") for block in blocks)


def extract_json(text: str) -> dict:
    """Models wrap JSON in fences or add a sentence. Dig it out."""
    text = text.strip()
    fence = re.search(r"```(?:json)?\s*(.+?)```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("no JSON object in the model response")
    return json.loads(text[start : end + 1])


# --------------------------------------------------------------------------
# Frame selection
# --------------------------------------------------------------------------
def frames_for_span(
    start: float, end: float, frame_keys: list[str], frame_timestamps: list[float]
) -> list[tuple[float, str]]:
    """Frames within +/- the window of a phrase, closest to the end first.

    The frame at the *end* of the phrase is the most informative: it is the
    moment she judged the dish done.
    """
    if not frame_keys or not frame_timestamps:
        return []
    lo, hi = start - FRAME_WINDOW_BEFORE, end + FRAME_WINDOW_AFTER
    candidates = [
        (ts, key)
        for ts, key in zip(frame_timestamps, frame_keys)
        if lo <= ts <= hi
    ]
    if not candidates:
        # Nothing in the window: take the single nearest frame and let the
        # model return low confidence, rather than returning no picture at all.
        nearest = min(
            zip(frame_timestamps, frame_keys), key=lambda pair: abs(pair[0] - end)
        )
        return [nearest]
    candidates.sort(key=lambda pair: abs(pair[0] - end))
    return candidates[:MAX_FRAMES_PER_PHRASE]


def _image_block(s3, bucket: str, key: str) -> dict | None:
    try:
        obj = s3.get_object(Bucket=bucket, Key=key)
        return {
            "image": {
                "format": "jpeg",
                "source": {"bytes": obj["Body"].read()},
            }
        }
    except Exception as error:  # noqa: BLE001
        log("agent_steps", "frame_read_failed", key=key, error=str(error))
        return None


# --------------------------------------------------------------------------
# Pass 1 - segmentation
# --------------------------------------------------------------------------
def segment(transcript: dict, dish_name: str) -> dict:
    model_id = os.environ["BEDROCK_TEXT_MODEL_ID"]
    prompt = segment_user_prompt(
        dish_name=dish_name,
        duration=transcript.get("durationSec", 0),
        segments=transcript.get("segments", []),
    )
    text = converse(model_id, SEGMENT_SYSTEM_V3, [{"text": prompt}], max_tokens=4000)
    payload = extract_json(text)

    problems = validate_steps(payload, transcript.get("durationSec"))
    if problems:
        # One repair attempt. A second failure means the fallback parser.
        log("agent_steps", "segment_invalid", problems=problems[:5])
        repaired = converse(
            model_id,
            SEGMENT_SYSTEM_V3,
            [{"text": prompt + "\n\n" + REPAIR_PROMPT.format(problems="; ".join(problems[:5]))}],
            max_tokens=4000,
        )
        payload = extract_json(repaired)
        problems = validate_steps(payload, transcript.get("durationSec"))
        if problems:
            raise ValueError(f"segmentation still invalid: {problems[:3]}")
    return payload


# --------------------------------------------------------------------------
# Pass 2 - vision grounding
# --------------------------------------------------------------------------
def ground_phrase(
    s3, step: dict, frame_keys: list[str], frame_timestamps: list[float], bucket: str
) -> dict:
    model_id = os.environ["BEDROCK_VISION_MODEL_ID"]
    phrase = step.get("andaazPhrase")
    span = frames_for_span(float(step["start"]), float(step["end"]), frame_keys, frame_timestamps)
    if not span:
        return {}

    content: list[dict] = [
        {
            "text": vision_user_prompt(
                said=step.get("said", ""),
                phrase=str(phrase),
                at=float(step["end"]),
                timestamps=[ts for ts, _ in span],
            )
        }
    ]
    for ts, key in span:
        content.append({"text": f"frame at {ts:.1f}s:"})
        block = _image_block(s3, bucket, key)
        if block:
            content.append(block)

    text = converse(model_id, VISION_SYSTEM_V2, content, max_tokens=1200)
    result = extract_json(text)
    result["_bestFrameKey"] = next(
        (key for ts, key in span if abs(ts - float(result.get("bestFrameTs", ts))) < 1e-6),
        span[0][1],
    )
    return result


# --------------------------------------------------------------------------
# Merge
# --------------------------------------------------------------------------
def merge(segmented: dict, grounded: dict[int, dict]) -> list[RecipeStep]:
    steps: list[RecipeStep] = []
    for index, raw in enumerate(segmented["steps"], start=1):
        vision = grounded.get(index, {})
        merged = {
            **raw,
            "step": index,
            "estimate": vision.get("estimate"),
            "confidence": vision.get("confidence", "high" if not raw.get("andaazPhrase") else "low"),
            "cue": vision.get("cue") or _default_cue(raw),
            "frameKey": vision.get("_bestFrameKey"),
            "low": vision.get("low"),
            "high": vision.get("high"),
            "unit": vision.get("unit"),
        }
        steps.append(RecipeStep.from_agent(merged, index))
    return steps


def _default_cue(raw: dict) -> str:
    if raw.get("andaazPhrase"):
        return f"look for the moment she says '{raw['andaazPhrase']}'"
    return ""


# --------------------------------------------------------------------------
# Handler
# --------------------------------------------------------------------------
def handler(event, context):
    timer = Timer()
    job_id = event["jobId"]
    ddb.update_job(job_id, stage="UNDERSTANDING")

    s3 = boto3.client("s3")
    bucket = artifacts_bucket()
    transcript = json.loads(
        s3.get_object(Bucket=bucket, Key=event["transcriptKey"])["Body"].read()
    )
    frame_keys = event.get("frameKeys", [])
    frame_timestamps = event.get("frameTimestamps", [])
    model_id = os.environ["BEDROCK_TEXT_MODEL_ID"]

    try:
        segmented = segment(transcript, event.get("dishName", ""))
    except Exception as error:  # noqa: BLE001
        log("agent_steps", "fallback", jobId=job_id, reason=f"segmentation: {error}")
        payload = fallback_steps(transcript.get("segments", []), frame_keys, frame_timestamps)
        return {
            **event,
            "steps": payload["steps"],
            "modelId": None,
            "promptVersion": payload["promptVersion"],
            "usedFallback": True,
        }

    phrases = [s for s in segmented["steps"] if s.get("andaazPhrase")][:MAX_ANDAZ_PHRASES]
    log("agent_steps", "segmented", jobId=job_id, steps=len(segmented["steps"]), andaaz=len(phrases))

    grounded: dict[int, dict] = {}
    for raw in phrases:
        index = segmented["steps"].index(raw) + 1
        try:
            grounded[index] = ground_phrase(s3, raw, frame_keys, frame_timestamps, bucket)
        except Exception as error:  # noqa: BLE001
            # One bad phrase must not kill the recipe. Leave it unquantified and
            # low confidence; the family will fill it in.
            log("agent_steps", "grounding_failed", jobId=job_id, step=index, error=str(error))
            grounded[index] = {}

    ddb.update_job(job_id, stage="WRITING")
    steps = merge(segmented, grounded)

    log(
        "agent_steps", "ok", jobId=job_id, steps=len(steps),
        estimates=sum(1 for s in steps if s.estimate), durationMs=timer.ms,
    )
    return {
        **event,
        "steps": [s.to_api() for s in steps],
        "modelId": model_id,
        "promptVersion": f"{SEGMENT_PROMPT_VERSION}+{VISION_PROMPT_VERSION}",
        "usedFallback": False,
    }
