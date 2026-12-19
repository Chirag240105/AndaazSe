"""Stage 3a — start_transcribe.

Starts an async Transcribe job on the extracted audio and returns its name.
Step Functions then polls with check_transcribe; we do not wait inside a
Lambda, because Transcribe on a 4-minute file takes longer than a comfortable
Lambda timeout.

Contract:
  in : {..., audioKey}
  out: {..., transcriptionJobName}
"""

from __future__ import annotations

import os
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.s3keys import artifacts_bucket  # noqa: E402


def handler(event, context):
    timer = Timer()
    job_id = event["jobId"]
    ddb.update_job(job_id, stage="LISTENING")

    name = f"andaaz-{job_id}-{uuid.uuid4().hex[:6]}"
    media_uri = f"s3://{artifacts_bucket()}/{event['audioKey']}"

    boto3.client("transcribe").start_transcription_job(
        TranscriptionJobName=name,
        LanguageCode=os.environ.get("TRANSCRIBE_LANGUAGE_CODE", "hi-IN"),
        MediaFormat="wav",
        Media={"MediaFileUri": media_uri},
        # Word-level timings are the whole point: they let us align a phrase
        # with a frame. Without them the vision stage has nothing to look at.
        Settings={"ShowSpeakerLabels": False, "ChannelIdentification": False},
        OutputBucketName=artifacts_bucket(),
        OutputKey=f"jobs/{job_id}/transcribe-raw.json",
    )

    log("start_transcribe", "started", jobId=job_id, transcriptionJobName=name, durationMs=timer.ms)
    return {**event, "transcriptionJobName": name}
