# AGENTS.md

## Project

`fastmcp-server` is a Python FastMCP HTTP service that exposes:
- `get_weather_by_city`
- `get_transactions_by_user`

## Stack

- Python 3
- FastMCP
- Starlette / Uvicorn
- SQLite

## Setup

- Install deps with `pip install -r requirements.txt`
- Main entrypoint: `src/mcp/server-https.py`
- Config lives in `src/mcp/config.py`

## Run

- Local dev server binds to `127.0.0.1:8080`
- The app prints a server token and per-user tokens at startup
- Auth works via `Authorization: Bearer <token>` or `?token=<token>`

## Data

- SQLite path: `database/web_accounting_system.db`
- Mount the whole `database/` directory, not just the `.db` file

## Notes

- `get_transactions_by_user` queries `type = -1` records
- Keep changes narrow and preserve the current API/tool names
- If you change `DATABASE_PATH`, update Docker mounts and docs together
