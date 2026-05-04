import secrets
import sqlite3
import sys
from pathlib import Path

from fastmcp import FastMCP
from starlette.middleware import Middleware
from starlette.requests import Request
from starlette.responses import JSONResponse

# Add parent directory to Python path.
sys.path.insert(0, str(Path(__file__).parent))
from config import DATABASE_PATH, HOST, PORT, SSL_CERTFILE, SSL_KEYFILE

mcp = FastMCP("My MCP Server")


TOKEN = secrets.token_hex(32)
user_tokens: dict[str, str] = {}
EXEMPT_PATHS = {"/", "/health", "/docs", "/openapi.json"}


def load_user_tokens() -> dict[str, str]:
    """Load user IDs from the database and generate an in-memory token for each."""
    global user_tokens
    user_tokens = {}
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        cursor = conn.execute('SELECT staff_id FROM "USER"')
        for (staff_id,) in cursor.fetchall():
            user_tokens[staff_id] = secrets.token_hex(16)
    finally:
        conn.close()
    return user_tokens


def is_valid_token(token: str) -> bool:
    return token in {TOKEN, *user_tokens.values()}


class AuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)

        if request.url.path in EXEMPT_PATHS:
            await self.app(scope, receive, send)
            return

        token = None
        auth_header = request.headers.get("Authorization")
        if auth_header:
            parts = auth_header.split(maxsplit=1)
            if len(parts) == 2 and parts[0].lower() == "bearer":
                token = parts[1]

        if not token:
            token = request.query_params.get("token")

        if not token:
            response = JSONResponse(
                status_code=401,
                content={
                    "error": "Missing token (use Authorization: Bearer <token> or ?token=<token>)"
                },
            )
            await response(scope, receive, send)
            return

        if not is_valid_token(token):
            response = JSONResponse(
                status_code=401,
                content={"error": "Invalid token"},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)


app = mcp.http_app(
    path="/mcp",
    transport="http",
    middleware=[Middleware(AuthMiddleware)],
)


def get_runtime_host() -> str:
    return "127.0.0.1" if sys.stdout.isatty() else HOST


def should_enable_ssl() -> bool:
    return Path(SSL_KEYFILE).is_file() and Path(SSL_CERTFILE).is_file()


def build_uvicorn_run_kwargs() -> dict:
    kwargs = {
        "app": app,
        "host": get_runtime_host(),
        "port": PORT,
    }
    if should_enable_ssl():
        kwargs["ssl_keyfile"] = SSL_KEYFILE
        kwargs["ssl_certfile"] = SSL_CERTFILE
    return kwargs


load_user_tokens()

print(f"\n{'=' * 50}")
print(f"MCP Server Token: {TOKEN}")
print(f"客户端配置示例 (URL参数): http://127.0.0.1:8080/mcp?token={TOKEN}")
print(f"客户端配置示例 (Header): Authorization: Bearer {TOKEN}")
print("\n用户 Token 列表:")
for uid, utoken in user_tokens.items():
    print(f"  user_id={uid}: {utoken}")
print(f"{'=' * 50}\n")


@mcp.tool(name="get_transactions_by_user", description="获取指定用户的消费记录")
def get_transactions_by_user(user_id: str, period: str):
    """
    Query spending records for the given staff ID and date period.
    """
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        cursor = conn.execute(
            'SELECT id FROM "USER" WHERE staff_id = ?',
            (user_id,),
        )
        user_db_id = cursor.fetchone()
        if not user_db_id:
            return {"error": "User not found"}

        user_id = user_db_id[0]

        cursor = conn.execute(
            'SELECT id FROM "ACCOUNT" WHERE user_id = ? AND is_deleted = 0',
            (user_id,),
        )
        account_ids = [row[0] for row in cursor.fetchall()]

        if not account_ids:
            return []

        if "-" in period and len(period) == 7:
            date_filter = f"{period}%"
        else:
            date_filter = f"{period}%"

        placeholders = ",".join(["?"] * len(account_ids))
        query = f"""
            SELECT id, type, item, date, "desc", amount, account_id, create_datetime
            FROM "TRANSACTION"
            WHERE type = -1 AND is_deleted = 0 AND account_id IN ({placeholders}) AND date LIKE ?
            ORDER BY date DESC
        """
        cursor = conn.execute(query, account_ids + [date_filter])
        columns = [desc[0] for desc in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]
    finally:
        conn.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(**build_uvicorn_run_kwargs())
