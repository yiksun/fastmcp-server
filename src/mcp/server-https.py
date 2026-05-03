import random
import secrets
import sqlite3
from fastmcp import FastMCP
from datetime import datetime
from starlette.responses import JSONResponse
import sys
from pathlib import Path

# 添加父目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))
from config import DATABASE_PATH, SSL_KEYFILE, SSL_CERTFILE, HOST, PORT

mcp = FastMCP("My MCP Server")
app = mcp.http_app()

# 生成随机 token（用于整体服务认证）
TOKEN = secrets.token_hex(32)

# 加载用户 token（内存中）
user_tokens = {}  # {user_id: token}


def load_user_tokens():
    """从数据库加载用户并为每个用户生成随机 token"""
    global user_tokens
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.execute("SELECT id, staff_id, username FROM \"USER\"")
    for row in cursor.fetchall():
        id, staff_id, username = row
        user_tokens[staff_id] = secrets.token_hex(16)
    conn.close()
    return user_tokens


# 启动时加载用户 token
load_user_tokens()

print(f"\n{'='*50}")
print(f"MCP Server Token: {TOKEN}")
print(f"客户端配置示例 (URL参数): http://127.0.0.1:8080/mcp?token={TOKEN}")
print(f"客户端配置示例 (Header): Authorization: Bearer {TOKEN}")
print(f"\n用户 Token 列表:")
for uid, utoken in user_tokens.items():
    print(f"  user_id={uid}: {utoken}")
print(f"{'='*50}\n")


@app.middleware("http")
async def auth_middleware(request, call_next):
    """验证 URL 参数或 Authorization 头中的 token"""
    # 跳过健康检查端点
    if request.url.path in ["/", "/health", "/docs", "/openapi.json"]:
        return await call_next(request)

    # 优先检查 Authorization 头
    auth_header = request.headers.get("Authorization")
    token = None

    if auth_header:
        try:
            scheme, token_from_header = auth_header.split()
            if scheme.lower() == "bearer":
                token = token_from_header
        except ValueError:
            pass

    # 如果 Authorization 头中没有，尝试从 URL 参数获取
    if not token:
        token = request.query_params.get("token")

    if not token:
        return JSONResponse(
            status_code=401,
            content={"error": "Missing token (use Authorization: Bearer <token> or ?token=<token>)"}
        )

    if token not in [TOKEN, *user_tokens.values()]:
        return JSONResponse(
            status_code=401,
            content={"error": "Invalid token"}
        )

    return await call_next(request)


@mcp.tool(name="get_weather_by_city", description="根据城市名称返回天气信息")
def get_weather_by_city(city: str) -> str:
    """
    根据城市名称返回天气信息
    city: 城市名称
    返 回: 天气信息
    """
    weather_conditions = ["晴朗", "多云", "小雨", "大雨", "雷阵雨", "阴天", "雪"]
    temperature = random.randint(-10, 35)
    condition = random.choice(weather_conditions)
    current_time: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"{current_time} - {city}的天气是{condition}，温度为{temperature}°C"


@mcp.tool(name="get_transactions_by_user", description="获取指定用户的消费记录")
def get_transactions_by_user(user_id: str, period: str):
    """
    根据用户ID和Token获取指定时间段的消费记录
    user_id: 用户ID
    period: 年份(月份)，例如"2023"或"2023-05"
    返回json格式的消费记录
    """
    conn = sqlite3.connect(DATABASE_PATH)

    # 根据user_id获取USER表中对应的id
    cursor = conn.execute(
        'SELECT id FROM "USER" WHERE staff_id = ?',
        (user_id,)
    )
    user_db_id = cursor.fetchone()
    if not user_db_id:
        conn.close()
        return {"error": "User not found"}
    user_id = user_db_id[0]

    # 获取该用户的所有账户ID
    cursor = conn.execute(
        'SELECT id FROM "ACCOUNT" WHERE user_id = ? AND is_deleted = 0',
        (user_id,)
    )
    account_ids = [row[0] for row in cursor.fetchall()]

    if not account_ids:
        conn.close()
        return []

    # 构建日期过滤条件
    if "-" in period and len(period) == 7:
        # 月份格式 "2024-12"
        date_filter = f"{period}%"
    else:
        # 年份格式 "2024"
        date_filter = f"{period}%"

    # 查询消费记录（type=-1 表示支出）
    placeholders = ",".join(["?"] * len(account_ids))
    query = f'''
        SELECT id, type, item, date, "desc", amount, account_id, create_datetime
        FROM "TRANSACTION"
        WHERE type = -1 AND is_deleted = 0 AND account_id IN ({placeholders}) AND date LIKE ?
        ORDER BY date DESC
    '''
    cursor = conn.execute(query, account_ids + [date_filter])
    columns = [desc[0] for desc in cursor.description]
    transactions = [dict(zip(columns, row)) for row in cursor.fetchall()]

    conn.close()
    return transactions


if __name__ == "__main__":
    # res = get_transactions("2024-12")
    # print(res)
    print(f"MCP Server Token: {TOKEN}")
    print(f"客户端配置示例: Authorization: Bearer {TOKEN}")
    # mcp.run(transport="http", host="0.0.0.0", port=8080)
    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8080
    )

    # uvicorn.run(
    #     app,
    #     host=HOST,
    #     port=PORT,
    #     ssl_keyfile=SSL_KEYFILE,
    #     ssl_certfile=SSL_CERTFILE,
    # )
