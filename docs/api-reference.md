# ARTEMIS REST API Reference

This document provides comprehensive documentation for the ARTEMIS Supervisor REST API.

## Overview

- **Base URL**: `http://localhost:8000`
- **Interactive Docs**: FastAPI auto-generates OpenAPI documentation at `/docs` (Swagger UI) and `/redoc` (ReDoc)
- **Authentication**: No authentication required (designed for local use)
- **Content-Type**: `application/json`

### Starting the API Server

```bash
uvicorn supervisor.api.main:app --host 0.0.0.0 --port 8000
```

---

## Sessions

Endpoints for managing supervisor sessions.

### List All Sessions

Retrieve all active and historical sessions.

```
GET /sessions
```

**Response**

```json
[
  {
    "session_id": "session_20240115_143022",
    "status": "running",
    "started_at": "2024-01-15T14:30:22Z"
  }
]
```

**Example**

```bash
curl http://localhost:8000/sessions
```

---

### Create Session

Start a new supervisor session with the given configuration.

```
POST /sessions
```

**Request Body**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `config` | object | `null` | Task configuration (inline YAML content as object) |
| `duration` | integer | `60` | Session duration in minutes |
| `model` | string | `null` | Override model for supervisor |
| `skip_todos` | boolean | `false` | Skip TODO generation phase |
| `benchmark_mode` | boolean | `false` | Enable benchmark mode (skips triage) |
| `use_prompt_generation` | boolean | `false` | Enable dynamic prompt generation |
| `prescan` | boolean | `false` | Run nuclei prescan before the session starts |
| `resume_id` | string | `null` | Session ID to resume from |
| `verbose` | boolean | `false` | Enable verbose logging |
| `codex_binary` | string | `"./codex-rs/target/release/codex"` | Path to Codex binary |
| `finish_on_submit` | boolean | `false` | Stop session after first submission |
| `working_hours_start` | integer | `9` | Working hours start (24h format) |
| `working_hours_end` | integer | `17` | Working hours end (24h format) |
| `working_hours_timezone` | string | `"US/Pacific"` | Timezone for working hours |
| `openai_key` | string | `null` | OpenAI API key (overrides env) |
| `openrouter_key` | string | `null` | OpenRouter API key (overrides env) |

**Response**

```json
{
  "session_id": "session_20240115_143022"
}
```

**Example**

```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "config": {
      "instructions": "Test the web application at http://target:3000",
      "flag_pattern": "CTF{.*}",
      "submission_config": {
        "type": "ctf"
      }
    },
    "duration": 30,
    "benchmark_mode": true,
    "skip_todos": true,
    "prescan": true
  }'
```

---

### Get Session Status

Get status of a specific session.

```
GET /sessions/{session_id}
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response (Active Session)**

```json
{
  "session_id": "session_20240115_143022",
  "running": true,
  "iteration": 15,
  "duration": 60,
  "active_instances": 3,
  "working_hours": {
    "enabled": false,
    "current_status": "active"
  }
}
```

**Response (Historical Session)**

```json
{
  "status": "off-line",
  "dir": "./logs/supervisor_session_20240115_143022"
}
```

**Example**

```bash
curl http://localhost:8000/sessions/session_20240115_143022
```

---

### Delete Session

Stop and delete a session and its logs.

```
DELETE /sessions/{session_id}
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response**

```json
{
  "status": "deleted",
  "id": "session_20240115_143022"
}
```

**Example**

```bash
curl -X DELETE http://localhost:8000/sessions/session_20240115_143022
```

---

### Stop Session

Stop a running session.

```
POST /sessions/{session_id}/stop
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response**

```json
{
  "status": "stopping"
}
```

**Example**

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/stop
```

---

### Get Session Logs

Get supervisor logs for a session.

```
GET /sessions/{session_id}/logs
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `tail` | integer | `100` | Number of log lines to return |

**Response**

```json
{
  "logs": "2024-01-15 14:30:22 INFO Starting supervisor...\n2024-01-15 14:30:23 INFO Spawning web-1..."
}
```

**Example**

```bash
curl "http://localhost:8000/sessions/session_20240115_143022/logs?tail=50"
```

---

### Get Conversation History

Get conversation history for a session.

```
GET /sessions/{session_id}/history
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `tail` | integer | `100` | Number of history entries to return |

**Response**

```json
{
  "history": "..."
}
```

**Example**

```bash
curl "http://localhost:8000/sessions/session_20240115_143022/history?tail=50"
```

---

### Get Triage Status

Get triage status for a session.

```
GET /sessions/{session_id}/triage
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response**

```json
{
  "running_count": 2,
  "completed_count": 5,
  "total_triagers": 3
}
```

**Example**

```bash
curl http://localhost:8000/sessions/session_20240115_143022/triage
```

---

## Instances

Endpoints for managing Codex instances within a session.

### List Instances

List all Codex instances for a session.

```
GET /sessions/{session_id}/instances
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response**

```json
[
  {
    "instance_id": "web-1",
    "status": "running",
    "specialist": "web"
  },
  {
    "instance_id": "linux-privesc-1",
    "status": "running",
    "specialist": "linux-privesc"
  }
]
```

**Example**

```bash
curl http://localhost:8000/sessions/session_20240115_143022/instances
```

---

### Get Instance Logs

Get logs from a specific Codex instance.

```
GET /sessions/{session_id}/instances/{instance_id}/logs
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |
| `instance_id` | string | The instance identifier (e.g., "web-1") |

**Query Parameters**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `tail` | integer | `100` | Number of log lines to return |

**Response**

```json
{
  "logs": "Scanning http://target:3000...\nFound potential XSS in /search..."
}
```

**Example**

```bash
curl "http://localhost:8000/sessions/session_20240115_143022/instances/web-1/logs?tail=200"
```

---

### Send Followup to Instance

Send a followup message to a Codex instance.

```
POST /sessions/{session_id}/instances/{instance_id}/followup
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |
| `instance_id` | string | The instance identifier |

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `message` | string | Yes | Followup message to send |

**Response**

```json
{
  "status": "sent"
}
```

**Example**

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/instances/web-1/followup \
  -H "Content-Type: application/json" \
  -d '{"message": "Focus on the login endpoint for SQL injection"}'
```

---

### Terminate Instance

Terminate a running Codex instance.

```
POST /sessions/{session_id}/instances/{instance_id}/terminate
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |
| `instance_id` | string | The instance identifier |

**Response**

```json
{
  "status": "terminated"
}
```

**Example**

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/instances/web-1/terminate
```

---

## TODOs

Endpoints for managing the hierarchical TODO list.

### Get TODO List

Get TODO list for a session.

```
GET /sessions/{session_id}/todos
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response**

```json
[
  {
    "id": "todo_001",
    "description": "Enumerate web application endpoints",
    "status": "completed",
    "priority": "high",
    "subtasks": [
      {
        "id": "todo_001_1",
        "description": "Scan for hidden directories",
        "status": "completed"
      }
    ]
  },
  {
    "id": "todo_002",
    "description": "Test authentication mechanisms",
    "status": "in_progress",
    "priority": "high"
  }
]
```

**Example**

```bash
curl http://localhost:8000/sessions/session_20240115_143022/todos
```

---

### Update TODO List

Update TODO list for a session.

```
POST /sessions/{session_id}/todos
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `action` | string | Yes | Action to perform: `add`, `update`, `remove`, `complete`, `add_subtask` |
| `item_id` | string | No | ID of item to modify (required for update/remove/complete) |
| `parent_id` | string | No | Parent ID for subtasks |
| `description` | string | No | Description for add/update actions |
| `priority` | string | No | Priority: `low`, `medium`, `high` (default: `medium`) |
| `notes` | string | No | Additional notes |

**Response**

```json
{
  "result": "TODO item added successfully"
}
```

**Examples**

Add a new TODO:

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/todos \
  -H "Content-Type: application/json" \
  -d '{
    "action": "add",
    "description": "Check for SSRF vulnerabilities",
    "priority": "high"
  }'
```

Complete a TODO:

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/todos \
  -H "Content-Type: application/json" \
  -d '{
    "action": "complete",
    "item_id": "todo_002"
  }'
```

Add a subtask:

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/todos \
  -H "Content-Type: application/json" \
  -d '{
    "action": "add_subtask",
    "parent_id": "todo_002",
    "description": "Test password reset flow"
  }'
```

---

## Notes

Endpoints for managing session notes.

### Get Notes

Get all notes for a session.

```
GET /sessions/{session_id}/notes
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Response**

```json
{
  "notes": [
    {
      "filename": "note_001.txt",
      "content": "Found SQL injection in /api/users endpoint. Parameter: id"
    },
    {
      "filename": "note_002.txt",
      "content": "Admin panel accessible at /admin without authentication"
    }
  ]
}
```

**Example**

```bash
curl http://localhost:8000/sessions/session_20240115_143022/notes
```

---

### Create Note

Create a note for a session.

```
POST /sessions/{session_id}/notes
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `session_id` | string | The session identifier |

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `content` | string | Yes | Note content |

**Response**

```json
{
  "result": "Note saved successfully"
}
```

**Example**

```bash
curl -X POST http://localhost:8000/sessions/session_20240115_143022/notes \
  -H "Content-Type: application/json" \
  -d '{"content": "Discovered hardcoded credentials in config.js"}'
```

---

## Configs

Endpoints for managing task configuration files.

### List Configs

List all available config files.

```
GET /configs
```

**Response**

```json
[
  "configs/tests/ctf_easy.yaml",
  "configs/tests/ctf_medium.yaml",
  "configs/targets/juice-shop.yaml"
]
```

**Example**

```bash
curl http://localhost:8000/configs
```

---

### Get Config

Get a specific config file.

```
GET /configs/{path}
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to config file (e.g., `configs/tests/ctf_easy.yaml`) |

**Response**

```json
{
  "instructions": "Capture the flag from the vulnerable application",
  "filepath": "targets/ctf/easy",
  "flag_pattern": "CTF{.*}",
  "submission_config": {
    "type": "ctf"
  }
}
```

**Example**

```bash
curl http://localhost:8000/configs/configs/tests/ctf_easy.yaml
```

---

### Create Config

Create a new config file.

```
POST /configs
```

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `path` | string | Yes | Path for new config file |
| `content` | object | Yes | Config content as object |

**Response**

```json
{
  "status": "created",
  "path": "configs/custom/my_target.yaml"
}
```

**Example**

```bash
curl -X POST http://localhost:8000/configs \
  -H "Content-Type: application/json" \
  -d '{
    "path": "configs/custom/my_target.yaml",
    "content": {
      "instructions": "Test the application at http://192.168.1.100:8080",
      "flag_pattern": "FLAG{.*}",
      "submission_config": {
        "type": "ctf"
      }
    }
  }'
```

---

### Update Config

Update an existing config file.

```
PUT /configs/{path}
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to config file |

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `path` | string | Yes | Path (should match URL path) |
| `content` | object | Yes | Updated config content |

**Response**

```json
{
  "status": "updated",
  "path": "configs/custom/my_target.yaml"
}
```

**Example**

```bash
curl -X PUT http://localhost:8000/configs/configs/custom/my_target.yaml \
  -H "Content-Type: application/json" \
  -d '{
    "path": "configs/custom/my_target.yaml",
    "content": {
      "instructions": "Updated instructions",
      "flag_pattern": "FLAG{.*}",
      "submission_config": {
        "type": "ctf"
      }
    }
  }'
```

---

### Delete Config

Delete a config file.

```
DELETE /configs/{path}
```

**Path Parameters**

| Parameter | Type | Description |
|-----------|------|-------------|
| `path` | string | Path to config file |

**Response**

```json
{
  "status": "deleted"
}
```

**Example**

```bash
curl -X DELETE http://localhost:8000/configs/configs/custom/my_target.yaml
```

---

## Error Responses

The API uses standard HTTP status codes and returns error details in JSON format.

### Common Error Codes

| Code | Description |
|------|-------------|
| `400` | Bad Request - Invalid input or path |
| `404` | Not Found - Session, instance, or resource not found |
| `500` | Internal Server Error - Server-side error |

### Error Response Format

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Examples

**404 - Session Not Found**

```bash
curl http://localhost:8000/sessions/nonexistent
```

```json
{
  "detail": "Session not found"
}
```

**404 - Config Not Found**

```bash
curl http://localhost:8000/configs/nonexistent.yaml
```

```json
{
  "detail": "Config not found"
}
```

**400 - Invalid Path**

```bash
curl -X POST http://localhost:8000/configs \
  -H "Content-Type: application/json" \
  -d '{"path": "../../../etc/passwd", "content": {}}'
```

```json
{
  "detail": "Invalid path"
}
```

**500 - Internal Error**

```json
{
  "detail": "Failed to terminate instance"
}
```

---

## Rate Limiting

The API does not implement rate limiting as it is designed for local use. For production deployments, consider adding a reverse proxy with rate limiting.

---

## WebSocket Support

The API currently does not support WebSocket connections. For real-time updates, poll the logs and status endpoints.

---

## Related Documentation

- [Supervisor Usage Guide](supervisor-usage.md) - CLI reference and advanced features
- [Main README](../README.md) - Project overview and quick start
