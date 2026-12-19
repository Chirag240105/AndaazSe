"""POST /upload-url — hand the browser a short-lived presigned PUT.

Why presigned and not a Lambda upload: a 40 MB video through API Gateway hits
the 10 MB payload limit. The browser uploads straight to S3 instead, and the
Lambda never touches the bytes.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared.log import Timer, log  # noqa: E402
from shared.models import new_job_id  # noqa: E402
from shared.responses import error, json_response, parse_body  # noqa: E402

ALLOWED_TYPES = {
    "video/mp4": "mp4",
    "video/quicktime": "mov",
    "video/x-m4v": "m4v",
}
PRESIGN_EXPIRY = 900


def handler(event, context):
    timer = Timer()
    body = parse_body(event)

    content_type = str(body.get("contentType") or "").lower().strip()
    filename = str(body.get("filename") or "video.mp4")
    try:
        size_bytes = int(body.get("sizeBytes") or 0)
    except (TypeError, ValueError):
        size_bytes = 0

    if content_type not in ALLOWED_TYPES:
        return error(400, "BAD_REQUEST", "MP4 ya MOV chahiye / MP4 or MOV only", event)

    max_mb = int(os.environ.get("MAX_UPLOAD_MB", "150"))
    if size_bytes and size_bytes > max_mb * 1024 * 1024:
        return error(
            413,
            "TOO_LARGE",
            f"That video is too big - keep it under {max_mb} MB (about 5 minutes)",
            event,
        )

    job_id = new_job_id()
    key = f"jobs/{job_id}/source.{ALLOWED_TYPES[content_type]}"

    upload_url = boto3.client("s3").generate_presigned_url(
        "put_object",
        Params={
            "Bucket": os.environ["RAW_BUCKET"],
            "Key": key,
            "ContentType": content_type,
        },
        ExpiresIn=PRESIGN_EXPIRY,
    )

    log(
        "upload_url",
        "ok",
        jobId=job_id,
        key=key,
        contentType=content_type,
        sizeBytes=size_bytes,
        filename=filename,
        durationMs=timer.ms,
    )
    return json_response(
        200,
        {"uploadUrl": upload_url, "s3Key": key, "jobId": job_id, "expiresIn": PRESIGN_EXPIRY},
        event,
    )
