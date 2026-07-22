# AI Prompts Used During Development

This document records the main prompts used to scaffold and implement the To-Do Serverless REST API.

## Prompt 1 – Project Scaffolding

```
Build a small serverless REST API demo using Python 3.12.

Requirements:
- One Lambda-compatible handler
- One DynamoDB table
- API Gateway-compatible routing
- DynamoDB Local via Docker Compose
- Local HTTP adapter that converts requests to Lambda events
- pytest for testing
- No AWS account or deployment required

First propose architecture, folder structure, dependencies, and implementation plan.
Do not generate all files until the structure is approved.
```

## Prompt 2 – CRUD Implementation

```
Implement the Lambda handler and DynamoDB access layer for a To-Do REST API.

Endpoints:
- POST /todos
- GET /todos
- GET /todos/{id}
- PUT /todos/{id}
- PATCH /todos/{id}/complete
- DELETE /todos/{id}

Data model: id (UUID), title, description, status (pending|completed),
createdAt, updatedAt (UTC ISO-8601).

Use environment variables TODO_TABLE_NAME and DYNAMODB_ENDPOINT.
Keep code simple. Use consistent JSON success/error responses.
Do not leak stack traces.
```

## Prompt 3 – Testing

```
Create pytest coverage for the Lambda handler using moto to mock DynamoDB.

Minimum tests:
1. Create to-do successfully
2. Create to-do without title -> 400
3. List to-dos
4. Get existing to-do
5. Get missing to-do -> 404
6. Update to-do
7. Complete to-do
8. Delete to-do
9. Invalid status -> 400

Tests should call lambda_handler directly with API Gateway-style events.
Do not require Docker or a real AWS environment.
```

## Prompt 4 – Code Review

```
Review the generated serverless To-Do API code for:
- incorrect DynamoDB usage
- missing validation
- incorrect HTTP status codes
- hard-coded credentials
- exception leakage to API clients
- unsafe logging of sensitive data
- unnecessary complexity or abstraction

Return actionable fixes only.
```

## Prompt 5 – Live Demo Modification (Example)

```
Add support for filtering list results by status.

Requirements:
- GET /todos?status=pending or GET /todos?status=completed
- Return HTTP 400 for invalid status query values
- Keep scan-based implementation acceptable for the demo
- Add one pytest case for the new behavior
- Do not refactor unrelated files
```

Use Prompt 5 during the live demonstration to show controlled AI-assisted modification.

## Manual Review Notes

After AI-generated code was produced, the following was checked manually:

- DynamoDB operations use correct keys and update expressions
- Validation covers title, description, status, and malformed JSON
- HTTP status codes match REST conventions (201, 200, 204, 400, 404, 405, 500)
- No real AWS credentials in the repository
- Unexpected exceptions return generic 500 responses without stack traces
- Logging records method, path, and todo ID only — not full request bodies
- pytest suite used to validate all CRUD paths before demo
