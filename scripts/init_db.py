import os
import sys
import time

import boto3
from botocore.exceptions import ClientError

TABLE_NAME = os.environ.get("TODO_TABLE_NAME", "Todos")
ENDPOINT_URL = os.environ.get("DYNAMODB_ENDPOINT", "http://localhost:8000")
REGION = os.environ.get("AWS_DEFAULT_REGION", "us-east-1")


def get_client():
    return boto3.client(
        "dynamodb",
        endpoint_url=ENDPOINT_URL,
        region_name=REGION,
    )


def table_exists(client) -> bool:
    try:
        client.describe_table(TableName=TABLE_NAME)
        return True
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ResourceNotFoundException":
            return False
        raise


def wait_for_table(client) -> None:
    for _ in range(20):
        response = client.describe_table(TableName=TABLE_NAME)
        status = response["Table"]["TableStatus"]
        if status == "ACTIVE":
            return
        time.sleep(0.5)

    raise RuntimeError(f"Table '{TABLE_NAME}' did not become ACTIVE in time")


def create_table(client) -> None:
    client.create_table(
        TableName=TABLE_NAME,
        AttributeDefinitions=[
            {"AttributeName": "id", "AttributeType": "S"},
        ],
        KeySchema=[
            {"AttributeName": "id", "KeyType": "HASH"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )


def main() -> int:
    client = get_client()

    if table_exists(client):
        print(f"Table '{TABLE_NAME}' already exists.")
    else:
        print(f"Creating table '{TABLE_NAME}'...")
        create_table(client)
        print("Waiting for table to become ACTIVE...")
        wait_for_table(client)

    print(f"DynamoDB table '{TABLE_NAME}' is ready at {ENDPOINT_URL}.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ClientError as exc:
        print(f"Failed to initialize DynamoDB table: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc
