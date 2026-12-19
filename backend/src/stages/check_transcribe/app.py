"""Stage 3b — check_transcribe.

Polls one Transcribe job, normalises the output into our transcript shape, and
tells Step Functions whether to wait again, continue, or fail.

Contract:
  in : {..., transcriptionJobName}
  out: {..., transcriptionStatus, transcriptKey, wordCount}   (when COMPLETED)
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.fallback import split_segments  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.s3keys import artifacts_bucket, transcript_key  # noqa: E402


def _normalise(raw: dict, job_id: str) -> dict:
    results = raw.get("results", {})
    transcripts = results.get("transcripts") or [{"transcript": ""}]
    items = results.get("items") or []

    words = [
        {
            "word": item.get("alternatives", [{}])[0].get("content", ""),
            "start": float(item["start_time"]),
            "end": float(item["end_time"]),
        }
        for item in items
        if item.get("type") == "pronunciation" and "start_time" in item
    ]

    segments = split_segments(words)
    duration = max((w["end"] for w in words), default=0.0)
    return {
        "jobId": job_id,
        "language": os.environ.get("TRANSCRIBE_LANGUAGE_CODE", "hi-IN"),
        "durationSec": round(duration, 2),
        "fullText": transcripts[0].get("transcript", ""),
        "words": words,
        "segments": [{k: s[k] for k in ("start", "end", "text")} for s in segments],
    }


def handler(event, context):
    timer = Timer()
    job_id = event["jobId"]
    client = boto3.client("transcribe")

    response = client.get_transcription_job(TranscriptionJobName=event["transcriptionJobName"])
    status = response["TranscriptionJob"]["TranscriptionJobStatus"]

    if status == "IN_PROGRESS" or status == "QUEUED":
        log("check_transcribe", "waiting", jobId=job_id, status=status, durationMs=timer.ms)
        return {**event, "transcriptionStatus": status}

    if status == "FAILED":
        reason = response["TranscriptionJob"].get("FailureReason", "unknown")
        raise RuntimeError(f"transcribe failed: {reason}")

    # COMPLETED: the raw result is already in S3 (we set OutputBucketName).
    s3 = boto3.client("s3")
    raw_obj = s3.get_object(
        Bucket=artifacts_bucket(), Key=f"jobs/{job_id}/transcribe-raw.json"
    )
    raw = json.loads(raw_obj["Body"].read())
    transcript = _normalise(raw, job_id)

    key = transcript_key(job_id)
    s3.put_object(
        Bucket=artifacts_bucket(),
        Key=key,
        Body=json.dumps(transcript, ensure_ascii=False).encode("utf-8"),
        ContentType="application/json",
    )

    ddb.update_job(job_id, transcriptKey=key)
    log(
        "check_transcribe", "completed", jobId=job_id,
        words=len(transcript["words"]), segments=len(transcript["segments"]),
        durationMs=timer.ms,
    )
    return {
        **event,
        "transcriptionStatus": "COMPLETED",
        "transcriptKey": key,
        "wordCount": len(transcript["words"]),
        "videoDurationSec": transcript["durationSec"],
    }
