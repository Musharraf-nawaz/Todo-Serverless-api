import logging
import re
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Callable

from src import db
from src.response import api_response, error_response, success_response
from src.validation import ValidationError, parse_json_body, validate_create_payload, validate_update_payload

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

RouteHandler = Callable[[dict], dict]

COMPLETE_PATH = re.compile(r"^/todos/(?P<id>[^/]+)/complete$")
TODO_BY_ID_PATH = re.compile(r"^/todos/(?P<id>[^/]+)$")
TODOS_PATH = "/todos"


def _normalize_path(path: str) -> str:
    if not path:
        return "/"
    path = path.split("?")[0]
    if not path.startswith("/"):
        path = f"/{path}"
    return path.rstrip("/") or "/"


def _get_path_parameters(path: str) -> dict | None:
    complete_match = COMPLETE_PATH.match(path)
    if complete_match:
        return {"id": complete_match.group("id")}

    todo_match = TODO_BY_ID_PATH.match(path)
    if todo_match:
        return {"id": todo_match.group("id")}

    return None


def _handle_create(event: dict) -> dict:
    payload = parse_json_body(event.get("body"))
    validated = validate_create_payload(payload)

    now = db.utc_now_iso()
    todo = {
        "id": str(uuid.uuid4()),
        "title": validated["title"],
        "description": validated["description"],
        "status": "pending",
        "createdAt": now,
        "updatedAt": now,
    }

    created = db.create_todo(todo)
    logger.info("Created todo id=%s title=%s", created["id"], created["title"])
    return success_response(201, created)


def _handle_list(_event: dict) -> dict:
    todos = db.list_todos()
    logger.info("Listed todos count=%d", len(todos))
    return success_response(200, todos)


def _handle_get(event: dict) -> dict:
    todo_id = event["pathParameters"]["id"]
    todo = db.get_todo(todo_id)

    if todo is None:
        logger.info("Todo not found id=%s", todo_id)
        return error_response(404, "NOT_FOUND", f"Todo with id '{todo_id}' was not found")

    logger.info("Retrieved todo id=%s", todo_id)
    return success_response(200, todo)


def _handle_update(event: dict) -> dict:
    todo_id = event["pathParameters"]["id"]
    payload = parse_json_body(event.get("body"))
    updates = validate_update_payload(payload)

    updated = db.update_todo(todo_id, updates)
    if updated is None:
        logger.info("Todo not found for update id=%s", todo_id)
        return error_response(404, "NOT_FOUND", f"Todo with id '{todo_id}' was not found")

    logger.info("Updated todo id=%s fields=%s", todo_id, ",".join(sorted(updates.keys())))
    return success_response(200, updated)


def _handle_complete(event: dict) -> dict:
    todo_id = event["pathParameters"]["id"]
    updated = db.complete_todo(todo_id)

    if updated is None:
        logger.info("Todo not found for complete id=%s", todo_id)
        return error_response(404, "NOT_FOUND", f"Todo with id '{todo_id}' was not found")

    logger.info("Completed todo id=%s", todo_id)
    return success_response(200, updated)


def _handle_delete(event: dict) -> dict:
    todo_id = event["pathParameters"]["id"]
    deleted = db.delete_todo(todo_id)

    if not deleted:
        logger.info("Todo not found for delete id=%s", todo_id)
        return error_response(404, "NOT_FOUND", f"Todo with id '{todo_id}' was not found")

    logger.info("Deleted todo id=%s", todo_id)
    return api_response(204)


def _route(method: str, path: str) -> tuple[RouteHandler | None, dict | None]:
    if path == TODOS_PATH and method == "POST":
        return _handle_create, None

    if path == TODOS_PATH and method == "GET":
        return _handle_list, None

    if COMPLETE_PATH.match(path) and method == "PATCH":
        return _handle_complete, _get_path_parameters(path)

    if TODO_BY_ID_PATH.match(path) and method == "GET":
        return _handle_get, _get_path_parameters(path)

    if TODO_BY_ID_PATH.match(path) and method == "PUT":
        return _handle_update, _get_path_parameters(path)

    if TODO_BY_ID_PATH.match(path) and method == "DELETE":
        return _handle_delete, _get_path_parameters(path)

    return None, None


def lambda_handler(event: dict, context=None) -> dict:
    method = event.get("httpMethod", "GET").upper()
    path = _normalize_path(event.get("path", "/"))

    logger.info("Incoming request method=%s path=%s", method, path)

    try:
        handler, path_parameters = _route(method, path)

        if handler is None:
            if path.startswith("/todos"):
                logger.info("Method not allowed method=%s path=%s", method, path)
                return error_response(
                    405,
                    "METHOD_NOT_ALLOWED",
                    f"Method {method} is not allowed for {path}",
                )

            logger.info("Route not found method=%s path=%s", method, path)
            return error_response(404, "NOT_FOUND", f"Route {path} was not found")

        routed_event = dict(event)
        routed_event["pathParameters"] = path_parameters

        return handler(routed_event)

    except ValidationError as exc:
        logger.info("Validation failed method=%s path=%s error=%s", method, path, exc.message)
        return error_response(400, exc.code, exc.message)

    except Exception:
        logger.exception("Unexpected error method=%s path=%s", method, path)
        return error_response(
            500,
            "INTERNAL_ERROR",
            "An unexpected error occurred",
        )


def _build_api_gateway_event(method: str, path: str, headers: dict, body: bytes) -> dict:
    content_path = _normalize_path(path.split("?")[0])
    body_text = body.decode("utf-8") if body else None

    return {
        "httpMethod": method.upper(),
        "path": content_path,
        "pathParameters": _get_path_parameters(content_path),
        "headers": headers,
        "body": body_text,
        "requestContext": {"requestId": "local-request"},
    }


class _LocalApiHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        logger.info("%s - %s", self.address_string(), format % args)

    def _handle(self) -> None:
        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length) if content_length > 0 else b""
        headers = {key: value for key, value in self.headers.items()}
        event = _build_api_gateway_event(self.command, self.path, headers, raw_body)
        result = lambda_handler(event)

        self.send_response(result.get("statusCode", 500))
        for header, value in result.get("headers", {}).items():
            self.send_header(header, value)
        self.end_headers()

        body = result.get("body")
        if body is not None:
            self.wfile.write(body.encode("utf-8"))

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()


def run_local_server(host: str = "127.0.0.1", port: int = 3000) -> None:
    server = HTTPServer((host, port), _LocalApiHandler)
    logger.info("Local API server running at http://%s:%s", host, port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down local API server")
        server.server_close()


if __name__ == "__main__":
    run_local_server()
