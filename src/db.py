import os
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError


def utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


def get_dynamodb_resource():
    endpoint_url = os.environ.get("DYNAMODB_ENDPOINT")
    region_name = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")

    kwargs = {"region_name": region_name}
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url

    return boto3.resource("dynamodb", **kwargs)


def get_table():
    table_name = os.environ["TODO_TABLE_NAME"]
    return get_dynamodb_resource().Table(table_name)


def create_todo(todo: dict) -> dict:
    table = get_table()
    table.put_item(Item=todo)
    return todo


def get_todo(todo_id: str) -> dict | None:
    table = get_table()
    response = table.get_item(Key={"id": todo_id})
    return response.get("Item")


def list_todos() -> list[dict]:
    table = get_table()
    response = table.scan()
    items = list(response.get("Items", []))
    while cursor := response.get("LastEvaluatedKey"):
        response = table.scan(ExclusiveStartKey=cursor)
        items.extend(response.get("Items", []))
    return items


def update_todo(todo_id: str, updates: dict) -> dict | None:
    table = get_table()
    existing = get_todo(todo_id)
    if existing is None:
        return None

    expression_parts = []
    expression_values = {}
    expression_names = {}

    for field, value in updates.items():
        expression_parts.append(f"#{field} = :{field}")
        expression_names[f"#{field}"] = field
        expression_values[f":{field}"] = value

    updated_at = utc_now_iso()
    expression_parts.append("#updatedAt = :updatedAt")
    expression_names["#updatedAt"] = "updatedAt"
    expression_values[":updatedAt"] = updated_at

    update_expression = "SET " + ", ".join(expression_parts)

    try:
        response = table.update_item(
            Key={"id": todo_id},
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_names,
            ExpressionAttributeValues=expression_values,
            ConditionExpression="attribute_exists(id)",
            ReturnValues="ALL_NEW",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return None
        raise

    return response.get("Attributes")


def complete_todo(todo_id: str) -> dict | None:
    return update_todo(todo_id, {"status": "completed"})


def delete_todo(todo_id: str) -> bool:
    table = get_table()
    existing = get_todo(todo_id)
    if existing is None:
        return False

    table.delete_item(Key={"id": todo_id})
    return True
