"""Stage 2 — extract_audio.

Container image function (ffmpeg is not available in the Python runtime).

Contract:
  in : {jobId, s3Key, ...}
  out: {..., audioKey, audioDurationSec}
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.s3keys import artifacts_bucket, audio_key, raw_bucket  # noqa: E402

TARGET_SAMPLE_RATE = 16000  # Transcribe is happiest at 16 kHz mono


def _duration_of(path: str) -> float:
    """Ask ffprobe how long the audio is."""
    out = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", path,
        ],
        capture_output=True, text=True, check=True,
    )
    try:
        return float(out.stdout.strip())
    except ValueError:
        return 0.0


def handler(event, context):
    timer = Timer()
    job_id = event["jobId"]
    ddb.update_job(job_id, stage="LISTENING")

    s3 = boto3.client("s3")
    with tempfile.TemporaryDirectory() as workdir:
        source = os.path.join(workdir, "source")
        target = os.path.join(workdir, "audio.wav")
        s3.download_file(raw_bucket(), event["s3Key"], source)

        # -vn: drop video, -ac 1: mono, -ar: 16 kHz, -af loudnorm: normalise
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", source, "-vn", "-ac", "1",
                "-ar", str(TARGET_SAMPLE_RATE), "-af", "loudnorm",
                "-f", "wav", target,
            ],
            capture_output=True, check=True,
        )

        key = audio_key(job_id)
        s3.upload_file(target, artifacts_bucket(), key)
        duration = _duration_of(target)

    if duration < 5:
        # A five-second clip cannot hold a recipe. Fail loudly, not silently.
        raise ValueError(f"audio too short ({duration:.1f}s) - is there sound in the video?")

    ddb.update_job(job_id, audioKey=key)
    log("extract_audio", "ok", jobId=job_id, audioKey=key, durationSec=duration, durationMs=timer.ms)
    return {**event, "audioKey": key, "audioDurationSec": round(duration, 2)}
