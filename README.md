# fastmcp-server
fastmcp-server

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