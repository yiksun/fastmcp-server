# fastmcp-server

`fastmcp-server` 是一个基于 FastMCP 的 HTTP MCP 服务，当前提供的工具包括：

- `get_weather_by_city`
- `get_transactions_by_user`

服务默认监听容器内 `8080` 端口，并通过 Bearer Token 或 URL Query Token 进行鉴权。

## Build

```bash
docker build -t fastmcp-server-https .
```

## Run

推荐挂载整个数据库目录，而不是只挂载单个 `.db` 文件：

```bash
docker run -d -p 8443:8080 \
  -v /var/www/database:/var/www/database \
  -e TZ=Asia/Shanghai \
  --name fastmcp-server-https \
  fastmcp-server-https
```

当前服务端配置中的数据库路径为：

```python
DATABASE_PATH = "/var/www/database/web_accounting_system.db"
```

因此容器内需要能访问 `/var/www/database/web_accounting_system.db`。

## Why Mount The Directory

不要只挂载单个数据库文件，例如：

```bash
-v /var/www/database/web_accounting_system.db:/var/www/database/web_accounting_system.db
```

更推荐挂载整个目录，原因包括：

- SQLite 在某些模式下会同时使用 `.db`、`.db-wal`、`.db-shm` 文件。
- 如果只挂载单个 `.db` 文件，容器可能读不到 WAL 增量数据。
- 某些同步方式会通过替换文件实现更新，单文件挂载可能让容器继续指向旧文件。

如果出现“数据库里已有新交易，但 MCP 返回结果缺少最新记录”的情况，优先检查数据库目录是否完整挂载。

## Verify Database In Container

可以进入容器检查数据库文件时间：

```bash
docker exec -it fastmcp-server-https sh
ls -al /var/www/database
```

也可以在宿主机检查数据库及其 sidecar 文件：

```bash
ls -al /var/www/database
ls -al /var/www/database/web_accounting_system.db*
```

如果宿主机存在 `.db-wal` 或 `.db-shm`，但容器内看不到，通常说明挂载方式不完整。

## MCP Client Config

## `mcp.json` with token validation

```json
{
  "mcpServers": {
    "my-fastmcp-server-https": {
      "url": "https://example.com/mcp",
      "type": "http",
      "disabled": true,
      "autoDiscovery": true,
      "headers": {
        "Authorization": "Bearer xxxxxxxxxxxxx"
      }
    }
  }
}
```

也可以把 token 放在 URL Query 中：

```json
{
  "mcpServers": {
    "my-fastmcp-server-https": {
      "url": "https://example.com/mcp?token=xxxxxxxxxxxxx",
      "type": "http",
      "disabled": true,
      "autoDiscovery": true,
      "headers": {
        "Authorization": "Bearer xxxxxxxxxxxxx"
      }
    }
  }
}
```

## Notes

- 服务启动时会打印服务 Token 和用户 Token。
- `get_transactions_by_user` 查询的是支出记录：`type = -1`。
- 如果修改了服务端 `config.py` 中的数据库路径，请同步调整 Docker 挂载路径。
