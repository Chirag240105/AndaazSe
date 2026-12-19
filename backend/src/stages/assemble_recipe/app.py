"""Stage 7 — assemble_recipe.

The only writer of STEP# rows, which keeps re-runs idempotent. It validates,
normalises (range enforcement lives in RecipeStep.normalise), writes, and marks
the job COMPLETE.

Contract:
  in : {..., steps[]}
  out: {..., recipeKey, summary}
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.models import RecipeStep, now_epoch  # noqa: E402
from shared.s3keys import artifacts_bucket, recipe_key  # noqa: E402


def handler(event, context):
    timer = Timer()
    job_id = event["jobId"]

    raw_steps = event.get("steps") or []
    if not raw_steps:
        raise ValueError("no steps to assemble")

    steps = [RecipeStep.from_agent(raw, index) for index, raw in enumerate(raw_steps, start=1)]
    # Drop anything without words: an empty step is worse than a missing one.
    steps = [s for s in steps if s.said.strip()]
    steps.sort(key=lambda s: s.start)
    for order, step in enumerate(steps, start=1):
        step.step = order

    written = ddb.delete_steps(job_id)  # idempotency: a re-run replaces, never duplicates
    for step in steps:
        ddb.put_step(step.to_ddb(job_id))

    recipe = {
        "jobId": job_id,
        "dishName": event.get("dishName", "Untitled dish"),
        "language": event.get("language", "hi-IN"),
        "generatedAt": now_epoch(),
        "modelId": event.get("modelId"),
        "promptVersion": event.get("promptVersion"),
        "usedFallback": bool(event.get("usedFallback")),
        "steps": [s.to_api() for s in steps],
    }
    key = recipe_key(job_id)
    boto3.client("s3").put_object(
        Bucket=artifacts_bucket(),
        Key=key,
        Body=json.dumps(recipe, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )

    summary = {
        "steps": len(steps),
        "andaazPhrases": sum(1 for s in steps if s.andaaz_phrase),
        "unverified": sum(1 for s in steps if not s.verified),
        "estimates": sum(1 for s in steps if s.estimate),
    }
    ddb.update_job(job_id, status="COMPLETE", stage="DONE", updatedAt=now_epoch())

    log("assemble_recipe", "ok", jobId=job_id, replaced=written, **summary, durationMs=timer.ms)
    return {**event, "recipeKey": key, "summary": summary}
