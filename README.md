# To-Do Serverless REST API

Local REST API demo using a Lambda-compatible handler, API Gateway-style events, and DynamoDB Local.

## Overview

This project demonstrates how a serverless-style application can be built and tested locally:

- One **Lambda-compatible handler** handles all REST routes
- One **DynamoDB table** stores to-do items
- A **minimal local HTTP adapter** converts HTTP requests into API Gateway-style events
- **DynamoDB Local** (via Docker) provides persistence for live demos
- **pytest + moto** provides fast, isolated automated tests

## Architecture

```
HTTP Request
  → Local API adapter (same Lambda handler module)
  → API Gateway-compatible event
  → Lambda handler (src/handler.py)
  → DynamoDB access layer (src/db.py)
  → DynamoDB Local (Docker, localhost:8000)
```

The same `lambda_handler` function is used for both local execution and would be used in AWS Lambda deployment.

## Prerequisites

- Python 3.12+
- Docker
- Docker Compose

## Setup

From the project root:

```bash
docker compose up -d
pip install -r requirements.txt
copy .env.example .env
python scripts/init_db.py
python -m src.handler
```

On Linux/macOS, use `cp .env.example .env` instead of `copy`.

Set local-only dummy AWS credentials before running (required by boto3 for DynamoDB Local):

```bash
set AWS_ACCESS_KEY_ID=local
set AWS_SECRET_ACCESS_KEY=local
```

On Linux/macOS:

```bash
export AWS_ACCESS_KEY_ID=local
export AWS_SECRET_ACCESS_KEY=local
```

The API listens on `http://localhost:3000`.

## API Testing

### Create To-Do

```bash
curl -X POST http://localhost:3000/todos ^
  -H "Content-Type: application/json" ^
  -d "{\"title\":\"Complete assignment\",\"description\":\"Finish serverless API demo\"}"
```

Linux/macOS:

```bash
curl -X POST http://localhost:3000/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Complete assignment","description":"Finish serverless API demo"}'
```

### List To-Dos

```bash
curl http://localhost:3000/todos
```

### Get Single To-Do

```bash
curl http://localhost:3000/todos/{id}
```

### Update To-Do

```bash
curl -X PUT http://localhost:3000/todos/{id} ^
  -H "Content-Type: application/json" ^
  -d "{\"title\":\"Updated title\",\"description\":\"Updated description\",\"status\":\"pending\"}"
```

Linux/macOS:

```bash
curl -X PUT http://localhost:3000/todos/{id} \
  -H "Content-Type: application/json" \
  -d '{"title":"Updated title","description":"Updated description","status":"pending"}'
```

### Mark To-Do Completed

```bash
curl -X PATCH http://localhost:3000/todos/{id}/complete
```

### Delete To-Do

```bash
curl -X DELETE http://localhost:3000/todos/{id}
```

REST Client examples are also available in `examples/requests.http`.

## Inspecting DynamoDB

To view persisted items in DynamoDB Local:

```bash
python scripts/inspect_db.py
```

## Automated Tests

Run the test suite (no Docker required):

```bash
pytest
```

Tests invoke `lambda_handler` directly with API Gateway-style events and use `moto` to mock DynamoDB.

## Cleanup

```bash
docker compose down
```

## AI-Assisted Development

This project was built with AI-assisted development (Cursor). During implementation:

- **Scaffolding:** AI proposed architecture, folder structure, and dependencies before code generation
- **Implementation:** AI generated initial handler, routing, validation, DynamoDB access, and tests
- **Manual review:** Generated code was reviewed for DynamoDB correctness, validation gaps, HTTP status codes, credential handling, and exception leakage
- **Validation:** pytest suite (9 tests) used to verify all CRUD operations and error cases
- **Security:** Checked for hard-coded credentials, unsafe input handling, and sensitive data in logs

See `AI_PROMPTS.md` for the main prompts used. Prompt 5 in that file is prepared for a live demo modification (e.g. adding status filtering to `GET /todos`).

## Limitations

- Local demonstration only
- No authentication or authorization
- No AWS deployment included
- No production hardening
- DynamoDB `scan` is used for listing (acceptable for this small demo)
- No CI/CD pipeline

## Environment Variables

Copy `.env.example` to `.env`:

```env
TODO_TABLE_NAME=Todos
DYNAMODB_ENDPOINT=http://localhost:8000
AWS_DEFAULT_REGION=us-east-1
```

If boto3 requires credentials for DynamoDB Local, use harmless local-only placeholders such as `AWS_ACCESS_KEY_ID=local` and `AWS_SECRET_ACCESS_KEY=local`. Do not use real AWS credentials.

## Demo Walkthrough

Follow these steps during a live demonstration:

### 1. Start local dependencies

```bash
docker compose up -d
pip install -r requirements.txt
```

### 2. Create the DynamoDB table

```bash
copy .env.example .env
set AWS_ACCESS_KEY_ID=local
set AWS_SECRET_ACCESS_KEY=local
python scripts/init_db.py
```

### 3. Run the API locally

```bash
python -m src.handler
```

API available at `http://localhost:3000`.

### 4. Execute CRUD operations

Use the cURL commands in the **API Testing** section above, or send requests from `examples/requests.http` using the VS Code / Cursor REST Client extension.

Suggested order: Create → List → Get → Update → Complete → Delete.

### 5. Inspect data in DynamoDB

Open a second terminal:

```bash
set TODO_TABLE_NAME=Todos
set DYNAMODB_ENDPOINT=http://localhost:8000
set AWS_DEFAULT_REGION=us-east-1
set AWS_ACCESS_KEY_ID=local
set AWS_SECRET_ACCESS_KEY=local
python scripts/inspect_db.py
```

This confirms API requests are persisted in DynamoDB Local.

### 6. Run automated tests

Open a third terminal (Docker not required for tests):

```bash
pytest
```

### 7. Live AI-assisted modification (optional)

Use Prompt 5 in `AI_PROMPTS.md` to add a small feature during the demo — for example, filtering todos by status on `GET /todos?status=pending`.

### Cleanup

```bash
docker compose down
```

## Project Structure

```
todo-serverless-api/
├── src/
│   ├── handler.py       # Lambda handler + local HTTP adapter
│   ├── db.py            # DynamoDB access
│   ├── validation.py    # Input validation
│   └── response.py      # JSON response helpers
├── scripts/
│   ├── init_db.py       # Create DynamoDB table
│   └── inspect_db.py    # View stored items
├── tests/
│   └── test_handler.py  # pytest suite
├── examples/
│   └── requests.http    # REST Client examples
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── README.md
└── AI_PROMPTS.md
```

## API Response Format

Success:

```json
{
  "success": true,
  "data": { }
}
```

Error:

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable message"
  }
}
```

Delete returns HTTP 204 with no body.

## Documentation Files

| File | Purpose |
|------|---------|
| `README.md` | Setup, architecture, API testing, demo walkthrough, cleanup |
| `AI_PROMPTS.md` | Main AI prompts and manual review notes |
| `examples/requests.http` | REST Client request examples |
| `.env.example` | Environment variable template |
