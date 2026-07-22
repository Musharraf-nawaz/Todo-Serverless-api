import os

import boto3
import pytest
from moto import mock_aws

from src.handler import lambda_handler

TABLE_NAME = "TodosTest"


@pytest.fixture(autouse=True)
def aws_credentials():
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_DEFAULT_REGION"] = "us-east-1"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"
    os.environ["TODO_TABLE_NAME"] = TABLE_NAME
    os.environ.pop("DYNAMODB_ENDPOINT", None)


@pytest.fixture
def dynamodb_table():
    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        resource.create_table(
            TableName=TABLE_NAME,
            KeySchema=[{"AttributeName": "id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield resource.Table(TABLE_NAME)


def invoke(method: str, path: str, body: dict | None = None):
    event = {
        "httpMethod": method,
        "path": path,
        "headers": {"Content-Type": "application/json"},
        "body": None if body is None else __import__("json").dumps(body),
    }
    return lambda_handler(event, None)


def parse_body(response: dict):
    body = response.get("body")
    return {} if body is None else __import__("json").loads(body)


def create_sample_todo():
    response = invoke(
        "POST",
        "/todos",
        {"title": "Test todo", "description": "Demo item"},
    )
    assert response["statusCode"] == 201
    return parse_body(response)["data"]


def test_create_todo_successfully(dynamodb_table):
    response = invoke(
        "POST",
        "/todos",
        {"title": "Complete assignment", "description": "Finish serverless API demo"},
    )

    assert response["statusCode"] == 201
    body = parse_body(response)
    assert body["success"] is True
    assert body["data"]["title"] == "Complete assignment"
    assert body["data"]["status"] == "pending"
    assert "id" in body["data"]


def test_create_todo_without_title_returns_400(dynamodb_table):
    response = invoke("POST", "/todos", {"description": "Missing title"})

    assert response["statusCode"] == 400
    body = parse_body(response)
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_list_todos(dynamodb_table):
    created = create_sample_todo()

    response = invoke("GET", "/todos")

    assert response["statusCode"] == 200
    body = parse_body(response)
    assert body["success"] is True
    assert len(body["data"]) == 1
    assert body["data"][0]["id"] == created["id"]


def test_get_existing_todo(dynamodb_table):
    created = create_sample_todo()

    response = invoke("GET", f"/todos/{created['id']}")

    assert response["statusCode"] == 200
    body = parse_body(response)
    assert body["data"]["id"] == created["id"]


def test_get_missing_todo_returns_404(dynamodb_table):
    response = invoke("GET", "/todos/missing-id")

    assert response["statusCode"] == 404
    body = parse_body(response)
    assert body["error"]["code"] == "NOT_FOUND"


def test_update_todo(dynamodb_table):
    created = create_sample_todo()

    response = invoke(
        "PUT",
        f"/todos/{created['id']}",
        {"title": "Updated title", "description": "Updated description", "status": "pending"},
    )

    assert response["statusCode"] == 200
    body = parse_body(response)
    assert body["data"]["title"] == "Updated title"
    assert body["data"]["description"] == "Updated description"


def test_complete_todo(dynamodb_table):
    created = create_sample_todo()

    response = invoke("PATCH", f"/todos/{created['id']}/complete")

    assert response["statusCode"] == 200
    body = parse_body(response)
    assert body["data"]["status"] == "completed"


def test_delete_todo(dynamodb_table):
    created = create_sample_todo()

    response = invoke("DELETE", f"/todos/{created['id']}")

    assert response["statusCode"] == 204
    assert "body" not in response

    get_response = invoke("GET", f"/todos/{created['id']}")
    assert get_response["statusCode"] == 404


def test_invalid_status_returns_400(dynamodb_table):
    created = create_sample_todo()

    response = invoke(
        "PUT",
        f"/todos/{created['id']}",
        {"status": "archived"},
    )

    assert response["statusCode"] == 400
    body = parse_body(response)
    assert body["error"]["code"] == "VALIDATION_ERROR"
