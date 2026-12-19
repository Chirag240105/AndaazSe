"""Key layout and presigning. One place, so no two stages disagree."""

from __future__ import annotations

import os
from typing import Optional

RAW_PREFIX = "jobs"
ARTIFACTS_PREFIX = "jobs"


def raw_bucket() -> str:
    return os.environ["RAW_BUCKET"]


def artifacts_bucket() -> str:
    return os.environ["ARTIFACTS_BUCKET"]


def source_key(job_id: str, extension: str = "mp4") -> str:
    return f"{RAW_PREFIX}/{job_id}/source.{extension.lstrip('.')}"


def audio_key(job_id: str) -> str:
    return f"{ARTIFACTS_PREFIX}/{job_id}/audio.wav"


def transcript_key(job_id: str) -> str:
    return f"{ARTIFACTS_PREFIX}/{job_id}/transcript.json"


def frames_prefix(job_id: str) -> str:
    return f"{ARTIFACTS_PREFIX}/{job_id}/frames/"


def frame_key(job_id: str, index: int) -> str:
    return f"{frames_prefix(job_id)}f_{index:04d}.jpg"


def recipe_key(job_id: str) -> str:
    return f"{ARTIFACTS_PREFIX}/{job_id}/recipe.json"


def presign_get(bucket: str, key: str, expires: int = 3600) -> Optional[str]:
    """Presigned GET, or None when the key is empty."""
    if not key:
        return None
    import boto3  # imported lazily so pure tests do not need it

    return boto3.client("s3").generate_presigned_url(
        "get_object",
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expires,
    )
