import random
from fastmcp import FastMCP
from datetime import datetime

mcp = FastMCP("My MCP Server")


@mcp.tool
def greet(my_name: str | None) -> str:
    """
    随机一个好友返回问候语
    my_name: 你的名字
    返 回: 问候语
    """
    name: str = random.choice(["Alice", "Bob", "Charlie", "Diana", "Eve"])
    current_time: str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"{current_time} - Hello, {my_name}! My name is {name}"


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8080)
