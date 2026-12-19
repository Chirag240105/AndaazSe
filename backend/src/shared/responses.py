"""HTTP responses for API Gateway HTTP API (payload format 2.0)."""

from __future__ import annotations

import json
import os
from typing import Any

_DEFAULT_ORIGINS = "http://localhost:5173"


def _cors_headers(event: dict | None = None) -> dict[str, str]:
    allowed = [o.strip() for o in os.environ.get("ALLOWED_ORIGINS", _DEFAULT_ORIGINS).split(",") if o.strip()]
    origin = ""
    if event:
        headers = event.get("headers") or {}
        origin = headers.get("origin") or headers.get("Origin") or ""
    allow = origin if origin in allowed else (allowed[0] if allowed else "*")
    return {
        "Access-Control-Allow-Origin": allow,
        "Access-Control-Allow-Headers": "content-type",
        "Access-Control-Allow-Methods": "GET,POST,PATCH,OPTIONS",
        "Content-Type": "application/json",
        "Vary": "Origin",
    }


def json_response(status: int, body: Any, event: dict | None = None) -> dict:
    return {
        "statusCode": status,
        "headers": _cors_headers(event),
        "body": json.dumps(body, ensure_ascii=False, default=str),
    }


def error(status: int, code: str, message: str, event: dict | None = None, **extra) -> dict:
    return json_response(status, {"error": code, "message": message, **extra}, event)


def parse_body(event: dict) -> dict:
    """Body may arrive as a string or (rarely) as a dict."""
    body = event.get("body")
    if body is None:
        return {}
    if isinstance(body, dict):
        return body
    try:
        parsed = json.loads(body)
        return parsed if isinstance(parsed, dict) else {}
    except (ValueError, TypeError):
        return {}


def path_param(event: dict, name: str) -> str | None:
    params = event.get("pathParameters") or {}
    return params.get(name)
