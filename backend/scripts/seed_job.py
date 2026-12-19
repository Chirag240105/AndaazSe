#!/usr/bin/env python3
"""Create a job from a local video, without a phone.

    python scripts/seed_job.py --video ../integration/samples/gajar-halwa.mp4

Uploads the file to the raw bucket, then calls create_job. Prints the job id so
you can watch the execution in the Step Functions console.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import boto3


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True, help="path to a local mp4/mov")
    parser.add_argument("--dish", default="Gajar ka halwa")
    parser.add_argument("--bucket", default=os.environ.get("RAW_BUCKET"))
    parser.add_argument("--function", default="andaaz-se-CreateJobFunction")
    args = parser.parse_args()

    if not args.bucket:
        print("Set RAW_BUCKET, or pass --bucket", file=sys.stderr)
        return 2
    if not os.path.exists(args.video):
        print(f"No such file: {args.video}", file=sys.stderr)
        return 2

    job_id = f"j_local{int(time.time()) % 100000:05d}"
    key = f"jobs/{job_id}/source.mp4"
    s3 = boto3.client("s3")
    print(f"uploading {args.video} -> s3://{args.bucket}/{key}")
    s3.upload_file(args.video, args.bucket, key, ExtraArgs={"ContentType": "video/mp4"})

    lam = boto3.client("lambda")
    payload = {"s3Key": key, "dishName": args.dish}
    print(f"invoking {args.function} with {payload}")
    response = lam.invoke(
        FunctionName=args.function,
        Payload=json.dumps({"body": json.dumps(payload)}).encode(),
    )
    result = json.loads(response["Payload"].read())
    body = json.loads(result.get("body", "{}"))
    print(json.dumps(body, indent=2))
    print(f"\nwatch: aws stepfunctions list-executions --state-machine-arn $PIPELINE_STATE_MACHINE_ARN")
    return 0 if result.get("statusCode") in (200, 201) else 1


if __name__ == "__main__":
    raise SystemExit(main())
