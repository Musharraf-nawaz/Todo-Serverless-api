import json
from typing import Any


def success_body(data: Any) -> str:
    return json.dumps({"success": True, "data": data})


def error_body(code: str, message: str) -> str:
    return json.dumps(
        {
            "success": False,
            "error": {
                "code": code,
                "message": message,
            },
        }
    )


def api_response(status_code: int, body: str | None = None) -> dict:
    response: dict = {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
    }
    if body is not None:
        response["body"] = body
    return response


def success_response(status_code: int, data: Any) -> dict:
    return api_response(status_code, success_body(data))


def error_response(status_code: int, code: str, message: str) -> dict:
    return api_response(status_code, error_body(code, message))
