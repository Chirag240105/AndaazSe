"""DynamoDB access. Single table, two access patterns that matter."""

from __future__ import annotations

import os
from typing import Any, Optional

_table = None


def table():
    """Cached table resource. Created once per cold start."""
    global _table
    if _table is None:
        import boto3

        _table = boto3.resource("dynamodb").Table(os.environ["JOBS_TABLE"])
    return _table


def put_item(item: dict[str, Any]) -> None:
    table().put_item(Item=item)


def put_step(item: dict[str, Any]) -> None:
    table().put_item(Item=item)


def update_job(job_id: str, **fields: Any) -> None:
    """Shallow update of the META row. Reserved words are aliased."""
    names = {"#status": "status", "#stage": "stage", "#msg": "message", "#failed": "failedAt"}
    sets, values = [], {}
    for key, value in fields.items():
        alias = f"#f_{key}"
        names[alias] = key
        values[f":f_{key}"] = value
        sets.append(f"{alias} = :f_{key}")
    if not sets:
        return
    table().update_item(
        Key={"PK": f"JOB#{job_id}", "SK": "META"},
        UpdateExpression="SET " + ", ".join(sets),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


def get_job(job_id: str) -> Optional[dict[str, Any]]:
    response = table().get_item(Key={"PK": f"JOB#{job_id}", "SK": "META"})
    return response.get("Item")


def get_steps(job_id: str) -> list[dict[str, Any]]:
    """One Query returns the job and all its steps."""
    from boto3.dynamodb.conditions import Key

    response = table().query(
        KeyConditionExpression=Key("PK").eq(f"JOB#{job_id}") & Key("SK").begins_with("STEP#")
    )
    items = response.get("Items", [])
    return sorted(items, key=lambda item: int(item.get("step", 0)))


def delete_steps(job_id: str) -> int:
    """Idempotency helper: a re-run must not duplicate steps."""
    items = get_steps(job_id)
    with table().batch_writer() as batch:
        for item in items:
            batch.delete_item(Key={"PK": item["PK"], "SK": item["SK"]})
    return len(items)
