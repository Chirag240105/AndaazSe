"""GET /jobs/{jobId} — status while running, the whole recipe when done.

The frontend polls this every 2.5 s. It must therefore be cheap: one Query,
plus presigned URLs only when the job is COMPLETE.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from shared import ddb  # noqa: E402
from shared.log import log  # noqa: E402
from shared.models import Job, RecipeStep  # noqa: E402
from shared.responses import error, json_response, path_param  # noqa: E402
from shared.s3keys import presign_get  # noqa: E402

FRAME_URL_EXPIRY = 3600


def handler(event, context):
    job_id = path_param(event, "jobId") or path_param(event, "proxy")
    if not job_id:
        return error(400, "BAD_REQUEST", "jobId is required", event)

    meta = ddb.get_job(job_id)
    if not meta:
        return error(404, "JOB_NOT_FOUND", "This recipe link has expired", event)

    job = Job(
        job_id=meta["jobId"],
        dish_name=meta.get("dishName", "Untitled dish"),
        status=meta.get("status", "QUEUED"),
        stage=meta.get("stage", "QUEUED"),
        s3_key=meta.get("s3Key", ""),
        audio_key=meta.get("audioKey"),
        transcript_key=meta.get("transcriptKey"),
        failed_at=meta.get("failedAt"),
        message=meta.get("message"),
        created_at=int(meta.get("createdAt", 0)),
    )

    if job.status == "COMPLETE":
        items = ddb.get_steps(job_id)
        bucket = os.environ["ARTIFACTS_BUCKET"]
        for item in items:
            step = RecipeStep(
                step=int(item.get("step", 0)),
                said=item.get("said", ""),
                start=float(item.get("start", 0)),
                end=float(item.get("end", 0)),
                cue=item.get("cue", ""),
                confidence=item.get("confidence", "low"),
                estimate=item.get("estimate"),
                said_roman=item.get("saidRoman"),
                andaaz_phrase=item.get("andaazPhrase"),
                frame_key=item.get("frameKey"),
                verified=bool(item.get("verified", False)),
                approved_by=item.get("approvedBy"),
                low=item.get("low"),
                high=item.get("high"),
                unit=item.get("unit"),
            )
            job.steps.append(step)

        payload = job.to_api(
            video_url=presign_get(os.environ["RAW_BUCKET"], job.s3_key, FRAME_URL_EXPIRY)
        )
        for step, item in zip(payload["recipe"]["steps"], items):
            step["frameUrl"] = presign_get(bucket, item.get("frameKey"), FRAME_URL_EXPIRY)
        log("get_job", "complete", jobId=job_id, steps=len(job.steps))
        return json_response(200, payload, event)

    log("get_job", "status", jobId=job_id, status=job.status, stage=job.stage)
    return json_response(200, job.to_api(), event)
