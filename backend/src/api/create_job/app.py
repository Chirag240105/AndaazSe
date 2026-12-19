"""POST /jobs — create the job row and start the Step Functions pipeline.

Fully implemented reference Lambda. It shows the pattern the other API
handlers follow: parse, validate, guard, write, start, respond. Nothing in
here knows what a recipe step is.
"""

from __future__ import annotations

import os
import sys
from typing import Any

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.models import Job, new_job_id, now_epoch  # noqa: E402
from shared.responses import error, json_response, parse_body  # noqa: E402

ALLOWED_PREFIX = "jobs/"
MAX_DISH_NAME = 80


def _validate(body: dict[str, Any]) -> str | None:
    s3_key = str(body.get("s3Key") or "").strip()
    if not s3_key:
        return "s3Key is required"
    if not s3_key.startswith(ALLOWED_PREFIX):
        return "s3Key must start with 'jobs/'"
    if ".." in s3_key:
        return "s3Key is not a valid path"
    return None


def _object_exists(bucket: str, key: str) -> bool:
    try:
        boto3.client("s3").head_object(Bucket=bucket, Key=key)
        return True
    except Exception:  # noqa: BLE001 - any failure means "not usable"
        return False


def handler(event, context):
    timer = Timer()
    body = parse_body(event)

    problem = _validate(body)
    if problem:
        return error(400, "BAD_REQUEST", problem, event)

    s3_key = str(body["s3Key"]).strip()
    dish_name = str(body.get("dishName") or "").strip()[:MAX_DISH_NAME] or "Untitled dish"

    if not _object_exists(os.environ["RAW_BUCKET"], s3_key):
        return error(
            400,
            "BAD_REQUEST",
            "The upload did not arrive. Please upload the video again.",
            event,
        )

    job_id = s3_key.split("/")[1] if len(s3_key.split("/")) > 1 else new_job_id()
    job = Job(
        job_id=job_id,
        dish_name=dish_name,
        status="QUEUED",
        stage="QUEUED",
        s3_key=s3_key,
        created_at=now_epoch(),
    )

    # Idempotent: a double tap must not create two pipelines for one video.
    existing = ddb.get_job(job_id)
    if existing and existing.get("status") in ("QUEUED", "RUNNING", "COMPLETE"):
        log("create_job", "duplicate", jobId=job_id, status=existing.get("status"))
        return json_response(
            200,
            {"jobId": job_id, "status": existing["status"], "statusUrl": f"/jobs/{job_id}"},
            event,
        )

    ddb.put_item(job.to_meta_item())

    execution = boto3.client("stepfunctions").start_execution(
        stateMachineArn=os.environ["PIPELINE_STATE_MACHINE_ARN"],
        name=f"{job_id}-{now_epoch()}",
        input=__import__("json").dumps(
            {
                "jobId": job_id,
                "pk": f"JOB#{job_id}",
                "s3Key": s3_key,
                "dishName": dish_name,
                "language": os.environ.get("TRANSCRIBE_LANGUAGE_CODE", "hi-IN"),
                "startedAt": job.created_at,
                "attempt": 1,
            }
        ),
    )

    log(
        "create_job",
        "started",
        jobId=job_id,
        executionArn=execution.get("executionArn"),
        durationMs=timer.ms,
    )
    return json_response(
        201,
        {
            "jobId": job_id,
            "status": "QUEUED",
            "statusUrl": f"/jobs/{job_id}",
            "executionArn": execution.get("executionArn"),
        },
        event,
    )
