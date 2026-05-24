# HTTP API

Base URL: `http://localhost:8080` (default `agentork serve`)

## Authentication

- Header: `X-API-Key: <key>`
- Set `AGENTORK_API_KEY` in the environment
- Development: `AGENTORK_AUTH_DISABLED=1` disables auth

## Endpoints

### `GET /health`

Health check.

### `POST /api/v1/runs`

Start a workflow run (background).

**Body:**

```json
{
  "config_path": "examples/sequential_pipeline.yaml",
  "inputs": {"key": "value"},
  "run_id": "optional-custom-id"
}
```

Or inline YAML:

```json
{
  "config_yaml": "name: my-flow\n...",
  "inputs": {}
}
```

**Response:**

```json
{
  "run_id": "uuid",
  "status": "running",
  "run_dir": "/path/.agentork/runs/uuid"
}
```

### `GET /api/v1/runs/{run_id}`

Run status and manifest.

### `POST /api/v1/runs/{run_id}/complete`

Mark run completed (callback / manual).

```json
{"metadata": {"note": "approved"}}
```

### `POST /api/v1/runs/{run_id}/cancel`

Cancel run.

## Example

```bash
export AGENTORK_AUTH_DISABLED=1
agentork serve &

curl -X POST http://localhost:8080/api/v1/runs \
  -H "Content-Type: application/json" \
  -d '{"config_path": "examples/sequential_pipeline.yaml"}'

curl http://localhost:8080/api/v1/runs/<run_id>
```
