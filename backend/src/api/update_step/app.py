"""PATCH /jobs/{jobId}/steps/{step} — the family's correction.

This is the human-in-the-loop write. It is what makes "Confirm with dadi" real
rather than a decorative badge.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from shared import ddb  # noqa: E402
from shared.log import log  # noqa: E402
from shared.ranges import ensure_range  # noqa: E402
from shared.responses import error, json_response, parse_body, path_param  # noqa: E402


def _rebuild_estimate(body: dict) -> str | None:
    """A correction is given as low/high/unit. Show it back as a range."""
    try:
        low = float(body["low"])
        high = float(body["high"])
    except (KeyError, TypeError, ValueError):
        return None
    if high < low:
        low, high = high, low
    unit = str(body.get("unit") or "").strip()
    text = f"{low:g} to {high:g}" + (f" {unit}" if unit else "")
    widened, _ = ensure_range(text)  # already a range; kept for safety
    return widened


def handler(event, context):
    job_id = path_param(event, "jobId")
    step_no = path_param(event, "step")
    if not job_id or not step_no:
        return error(400, "BAD_REQUEST", "jobId and step are required", event)

    meta = ddb.get_job(job_id)
    if not meta:
        return error(404, "JOB_NOT_FOUND", "This recipe link has expired", event)
    if meta.get("status") != "COMPLETE":
        return error(409, "JOB_NOT_READY", "The recipe is still being written", event)

    body = parse_body(event)
    updates: dict = {}

    estimate = _rebuild_estimate(body)
    if estimate:
        updates["estimate"] = estimate
        updates["low"] = body.get("low")
        updates["high"] = body.get("high")
        updates["unit"] = body.get("unit")
        # A human correction is authoritative, so it is high confidence.
        updates["confidence"] = "high"

    if "note" in body:
        updates["note"] = str(body["note"])[:500]
    if body.get("verified") is True:
        updates["verified"] = True
        updates["approvedBy"] = str(body.get("approvedBy") or "family")
        updates["GSI2PK"] = "VERIFIED"  # removes it from the unverified index
        updates["GSI2SK"] = f"{job_id}#{step_no}"

    if not updates:
        return error(400, "BAD_REQUEST", "Nothing to update", event)

    names, values, sets = {}, {}, []
    for key, value in updates.items():
        alias = f"#u_{key}"
        names[alias] = key
        values[f":u_{key}"] = value
        sets.append(f"{alias} = :u_{key}")

    ddb.table().update_item(
        Key={"PK": f"JOB#{job_id}", "SK": f"STEP#{int(step_no)}"},
        UpdateExpression="SET " + ", ".join(sets),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )

    log("update_step", "ok", jobId=job_id, step=step_no, fields=list(updates))
    return json_response(200, {"jobId": job_id, "step": int(step_no), **updates}, event)
