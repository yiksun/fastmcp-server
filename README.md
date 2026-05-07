# fastmcp-server

`fastmcp-server` is a FastMCP HTTP service that currently exposes one tool:

- `get_transactions_by_user`

The service listens on `/mcp` and accepts either `Authorization: Bearer <token>` or
`/mcp?token=<token>` for authentication.

## Install

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Run

```bash
python src/mcp/server-https.py
```

Runtime behavior:

- Local interactive runs bind to `127.0.0.1:8080`.
- Non-interactive runs use `HOST` and `PORT` from `src/mcp/config.py`.
- HTTPS is enabled only when both configured SSL files exist.
- On startup, the app prints one server token and refreshes one token per user into
  the SQLite table `"MCP_USER_TOKEN"`.

## Database

- Default database path: `database/web_accounting_system.db`
- Override path: set `DATABASE_PATH=/path/to/web_accounting_system.db`
- Mount the whole database directory, not only the `.db` file

Example query for a user's token:

```sql
SELECT token, generated_at
FROM "MCP_USER_TOKEN"
WHERE staff_id = ?;
```

## Test

```bash
pytest
```

The HTTP tests load the server against a temporary copy of the SQLite database so
the checked-in database file is not modified during the test run.

## Docker

Example container run:

```bash
docker run -d -p 8443:8080 \
  -v /var/www/database:/var/www/database \
  -e DATABASE_PATH=/var/www/database/web_accounting_system.db \
  -e TZ=Asia/Shanghai \
  --name fastmcp-server-https \
  fastmcp-server-https
```
