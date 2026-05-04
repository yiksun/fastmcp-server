# fastmcp-server

`fastmcp-server` 是一个基于 FastMCP 的 HTTP MCP 服务，当前提供的工具包括：
- `get_transactions_by_user`

服务默认监听容器内 `8080` 端口，并通过 Bearer Token 或 URL Query Token 进行鉴权。

## Install

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Run

```bash
python src/mcp/server-https.py
```

- 本地交互式终端默认绑定 `127.0.0.1:$PORT`，便于本机测试。
- 非交互式运行环境默认使用 `config.py` 中的 `HOST` 和 `PORT`，适合服务器或容器部署。
- 当 `config.py` 中配置的 `SSL_KEYFILE` 和 `SSL_CERTFILE` 文件都存在时，服务会自动启用 HTTPS。
- 如果证书文件不存在，服务会退回 HTTP 启动，方便本地开发。

## Test

```bash
pytest
```

## Data

推荐挂载整个数据库目录，而不是只挂载单个 `.db` 文件：

```bash
docker run -d -p 8443:8080 \
  -v /var/www/database:/var/www/database \
  -e TZ=Asia/Shanghai \
  --name fastmcp-server-https \
  fastmcp-server-https
```

## Notes

- 启动时会打印服务 token 和每个用户 token。
- `get_transactions_by_user` 查询的是 `type = -1` 记录。
- 如果修改 `config.py` 中的数据库路径，请同步更新 Docker 挂载路径。
