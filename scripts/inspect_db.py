import json
import os
import sys

import boto3

TABLE_NAME = os.environ.get("TODO_TABLE_NAME", "Todos")
ENDPOINT_URL = os.environ.get("DYNAMODB_ENDPOINT", "http://localhost:8000")
REGION = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")


def get_table():
    dynamodb = boto3.resource(
        "dynamodb",
        endpoint_url=ENDPOINT_URL,
        region_name=REGION,
    )
    return dynamodb.Table(TABLE_NAME)


def main() -> int:
    table = get_table()
    response = table.scan()
    items = response.get("Items", [])

    print(f"Table: {TABLE_NAME}")
    print(f"Endpoint: {ENDPOINT_URL}")
    print(f"Item count: {len(items)}")
    print("-" * 60)

    if not items:
        print("No items found.")
        return 0

    for index, item in enumerate(sorted(items, key=lambda row: row.get("createdAt", "")), start=1):
        print(f"[{index}]")
        print(json.dumps(item, indent=2, default=str))
        print("-" * 60)

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Failed to inspect DynamoDB table: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
