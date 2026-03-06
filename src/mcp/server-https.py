import random
import secrets
import requests
from fastmcp import FastMCP
from datetime import datetime
from starlette.responses import JSONResponse

mcp = FastMCP("My MCP Server")
app = mcp.http_app()

# 生成随机 token
TOKEN = secrets.token_hex(32)
print(f"\n{'='*50}")
print(f"MCP Server Token: {TOKEN}")
print(f"客户端配置示例 (URL参数): http://127.0.0.1:8080/mcp?token={TOKEN}")
print(f"客户端配置示例 (Header): Authorization: Bearer {TOKEN}")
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

    if token != TOKEN:
        return JSONResponse(
            status_code=401,
            content={"error": "Invalid token"}
        )

    return await call_next(request)


@mcp.tool(name="greet", description="向一个随机好友打招呼")
def greet(my_name: str | None) -> str:
    """
    随机一个好友返回问候语
    my_name: 你的名字
    返 回: 问候语
    """
    name: str = random.choice(["Alice", "Bob", "Charlie", "Diana", "Eve"])
    current_time: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"{current_time} - Hello, {my_name}! My name is {name}"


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


@mcp.tool(name="get_transactions", description="获取相应年份(月份)消费记录")
def get_transactions(period: str):
    """
    根据年份(月份)返回消费记录
    period: 年份(月份)，例如"2023"或"2023-05"
    返回json格式的消费记录
    """
    res = requests.get(f"https://eo.161985.xyz/api/v1/transactions/{period}")
    if res.status_code == 200:
        # 只要type=-1的记录
        transactions = [tx for tx in res.json() if tx.get("type") == -1]
        return transactions


if __name__ == "__main__":
    # res = get_transactions("2024-12")
    # print(res)
    print(f"MCP Server Token: {TOKEN}")
    print(f"客户端配置示例: Authorization: Bearer {TOKEN}")
    # mcp.run(transport="http", host="0.0.0.0", port=8080)
    import uvicorn

    # uvicorn.run(
    #     app,
    #     host="0.0.0.0",
    #     port=8080
    # )

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8080,
        ssl_keyfile="./www.161985.xyz.key",
        ssl_certfile="./www.161985.xyz.pem",
    )
