import json
from typing import Any

VALID_STATUSES = {"pending", "completed"}


class ValidationError(Exception):
    def __init__(self, message: str, code: str = "VALIDATION_ERROR"):
        super().__init__(message)
        self.message = message
        self.code = code


def _reject_json_constant(value: str) -> None:
    raise ValidationError("Malformed JSON in request body", "INVALID_JSON")


def parse_json_body(body: str | None) -> dict:
    if body is None or body.strip() == "":
        raise ValidationError("Request body is required", "INVALID_JSON")

    try:
        payload = json.loads(body, parse_constant=_reject_json_constant)
    except json.JSONDecodeError as exc:
        raise ValidationError("Malformed JSON in request body", "INVALID_JSON") from exc

    if not isinstance(payload, dict):
        raise ValidationError("Request body must be a JSON object", "INVALID_JSON")

    return payload


def validate_title(title: Any, *, required: bool = True) -> str:
    if title is None:
        if required:
            raise ValidationError("title is required")
        return ""

    if not isinstance(title, str):
        raise ValidationError("title must be a string")

    title = title.strip()
    if not title:
        raise ValidationError("title must be a non-empty string")

    return title


def validate_description(description: Any) -> str:
    if description is None:
        return ""

    if not isinstance(description, str):
        raise ValidationError("description must be a string")

    return description


def validate_status(status: Any) -> str:
    if status is None:
        raise ValidationError("status is required")

    if not isinstance(status, str):
        raise ValidationError("status must be a string")

    if status not in VALID_STATUSES:
        raise ValidationError('status must be "pending" or "completed"')

    return status


def validate_create_payload(payload: dict) -> dict:
    return {
        "title": validate_title(payload.get("title")),
        "description": validate_description(payload.get("description")),
    }


def validate_update_payload(payload: dict) -> dict:
    if not payload:
        raise ValidationError("At least one field must be provided for update")

    updates: dict = {}

    if "title" in payload:
        updates["title"] = validate_title(payload["title"])

    if "description" in payload:
        updates["description"] = validate_description(payload["description"])

    if "status" in payload:
        updates["status"] = validate_status(payload["status"])

    if not updates:
        raise ValidationError("At least one field must be provided for update")

    return updates
