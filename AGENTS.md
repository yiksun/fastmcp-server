# AGENTS.md

## Project

`fastmcp-server` is a Python FastMCP HTTP service.

The current checked-in server implementation registers one MCP tool:
- `get_transactions_by_user`

Keep this file aligned with the code in `src/mcp/server-https.py`, not with older or aspirational docs.

## Stack

- Python 3 locally, Python 3.11 in Docker
- FastMCP
- Starlette / Uvicorn
- SQLite
- Pytest / httpx for tests

## Important Files

- Entrypoint: `src/mcp/server-https.py`
- Config: `src/mcp/config.py`
- Tests: `tests/test_server_http.py`
- Container spec: `Dockerfile`
- SQLite database: `database/web_accounting_system.db`

## Runtime Behavior

- The MCP HTTP endpoint is mounted at `/mcp`
- Local interactive runs bind to `127.0.0.1:8080`
- Non-interactive runs use `HOST` and `PORT` from `src/mcp/config.py`
- Auth accepts either `Authorization: Bearer <token>` or `?token=<token>`
- Auth-exempt paths are `/`, `/health`, `/docs`, and `/openapi.json`
- On import/startup, the app generates one server token and refreshes per-user tokens into `MCP_USER_TOKEN` by reading `USER.staff_id` values from SQLite
- `DATABASE_PATH` defaults to `database/web_accounting_system.db` in the repo checkout and can be overridden with the `DATABASE_PATH` environment variable
- HTTPS is enabled only when both configured SSL files exist

## Data And Query Rules

- `DATABASE_PATH` is derived from `src/mcp/config.py`
- In the repository checkout, the database resolves to `database/web_accounting_system.db`
- `get_transactions_by_user` maps `staff_id` to `USER.id`, then finds active `ACCOUNT` rows, then queries `"TRANSACTION"`
- The transaction query only returns spending rows where `type = -1` and `is_deleted = 0`
- Results are ordered by `date DESC`
- Missing users return `{"error": "User not found"}`
- Users without active accounts return `[]`

## Setup And Test

- Prefer the project-local virtual environment in `venv/` for Python, pip, and pytest commands
- On Windows, prefer `venv\Scripts\python.exe -m ...` over system `python` when the virtual environment exists
- Install runtime deps with `pip install -r requirements.txt`
- Install test deps with `pip install -r requirements-dev.txt`
- Run locally with `python src/mcp/server-https.py`
- Run tests with `pytest`

## Change Guidelines

- Keep changes narrow and preserve the current MCP path, auth behavior, and tool name
- If you change startup auth, token loading, or exempt paths, update `tests/test_server_http.py` together
- If you change `DATABASE_PATH`, update Docker behavior and docs together
- Mount the whole `database/` directory, not just the `.db` file
- Re-check container path assumptions before changing config or Docker: `config.py` derives paths relative to the source tree, while `Dockerfile` currently copies only `src/`
