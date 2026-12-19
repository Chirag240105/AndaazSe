"""Stage 5 — sample_frames.

Container image function (ffmpeg). One frame every FRAME_INTERVAL_SECONDS,
capped at MAX_FRAMES so a long video cannot blow up the bill or the stage
timeout.

Contract:
  in : {jobId, s3Key, ...}
  out: {..., frameKeys[], frameTimestamps[]}
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

import boto3  # noqa: E402

from shared import ddb  # noqa: E402
from shared.log import Timer, log  # noqa: E402
from shared.s3keys import artifacts_bucket, frame_key, raw_bucket  # noqa: E402

DEFAULT_INTERVAL = 2.0
DEFAULT_MAX = 180
JPEG_QUALITY = "5"  # ffmpeg -q:v, 2 best .. 31 worst


def handler(event, context):
    timer = Timer()
    job_id = event["jobId"]
    ddb.update_job(job_id, stage="WATCHING")

    interval = float(os.environ.get("FRAME_INTERVAL_SECONDS", DEFAULT_INTERVAL))
    max_frames = int(os.environ.get("MAX_FRAMES", DEFAULT_MAX))

    s3 = boto3.client("s3")
    keys: list[str] = []
    timestamps: list[float] = []

    with tempfile.TemporaryDirectory() as workdir:
        source = os.path.join(workdir, "source.mp4")
        s3.download_file(raw_bucket(), event["s3Key"], source)
        pattern = os.path.join(workdir, "f_%04d.jpg")

        subprocess.run(
            [
                "ffmpeg", "-y", "-i", source,
                "-vf", f"fps=1/{interval},scale=640:-2",
                "-q:v", JPEG_QUALITY,
                "-frames:v", str(max_frames),
                pattern,
            ],
            capture_output=True, check=True,
        )

        produced = sorted(f for f in os.listdir(workdir) if f.startswith("f_"))
        for index, name in enumerate(produced, start=1):
            key = frame_key(job_id, index)
            s3.upload_file(os.path.join(workdir, name), artifacts_bucket(), key)
            keys.append(key)
            timestamps.append(round((index - 1) * interval, 2))

    if not keys:
        raise ValueError("no frames extracted - the file may not be a valid video")

    log("sample_frames", "ok", jobId=job_id, frames=len(keys), interval=interval, durationMs=timer.ms)
    return {**event, "frameKeys": keys, "frameTimestamps": timestamps}
