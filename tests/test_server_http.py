import contextlib
import io
import importlib.util
from pathlib import Path

from mcp import types as mcp_types
from starlette.testclient import TestClient


def load_server_module():
    path = Path(__file__).resolve().parents[1] / "src" / "mcp" / "server-https.py"
    spec = importlib.util.spec_from_file_location("server_https", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(module)
    return module


def test_auth_requires_token():
    mod = load_server_module()
    with TestClient(mod.app) as client:
        response = client.get("/mcp")
    assert response.status_code == 401


def test_auth_accepts_query_token():
    mod = load_server_module()
    with TestClient(mod.app) as client:
        init = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": mcp_types.LATEST_PROTOCOL_VERSION,
                "capabilities": mcp_types.ClientCapabilities().model_dump(exclude_none=True),
                "clientInfo": mcp_types.Implementation(name="pytest", version="1.0").model_dump(exclude_none=True),
            },
        }
        response = client.post(f"/mcp?token={mod.TOKEN}", json=init, headers={"Accept": "application/json, text/event-stream"})
    assert response.status_code != 401


def test_auth_accepts_bearer_token():
    mod = load_server_module()
    with TestClient(mod.app) as client:
        init = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": mcp_types.LATEST_PROTOCOL_VERSION,
                "capabilities": mcp_types.ClientCapabilities().model_dump(exclude_none=True),
                "clientInfo": mcp_types.Implementation(name="pytest", version="1.0").model_dump(exclude_none=True),
            },
        }
        response = client.post("/mcp", json=init, headers={"Authorization": f"Bearer {mod.TOKEN}", "Accept": "application/json, text/event-stream"})
    assert response.status_code != 401


def test_transactions_by_user_returns_transactions():
    mod = load_server_module()
    rows = mod.get_transactions_by_user("43905765", "2026-05")
    assert isinstance(rows, list)
    assert rows
    assert all(row["type"] == -1 for row in rows)
    assert rows == sorted(rows, key=lambda row: row["date"], reverse=True)


def test_transactions_by_user_user_not_found():
    mod = load_server_module()
    assert mod.get_transactions_by_user("missing-user", "2026-05") == {"error": "User not found"}


def test_transactions_by_user_without_accounts_returns_empty_list():
    mod = load_server_module()
    assert mod.get_transactions_by_user("415713902", "2026-05") == []


def test_build_uvicorn_run_kwargs_prefers_loopback_for_local_shell(monkeypatch):
    mod = load_server_module()
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "should_enable_ssl", lambda: False)

    kwargs = mod.build_uvicorn_run_kwargs()

    assert kwargs["host"] == "127.0.0.1"
    assert kwargs["port"] == mod.PORT
    assert "ssl_keyfile" not in kwargs
    assert "ssl_certfile" not in kwargs


def test_build_uvicorn_run_kwargs_uses_config_host_for_non_interactive_shell(monkeypatch):
    mod = load_server_module()
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(mod, "should_enable_ssl", lambda: False)

    kwargs = mod.build_uvicorn_run_kwargs()

    assert kwargs["host"] == mod.HOST
    assert kwargs["port"] == mod.PORT


def test_build_uvicorn_run_kwargs_includes_ssl_when_cert_files_exist(monkeypatch):
    mod = load_server_module()
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(mod, "should_enable_ssl", lambda: True)

    kwargs = mod.build_uvicorn_run_kwargs()

    assert kwargs["ssl_keyfile"] == mod.SSL_KEYFILE
    assert kwargs["ssl_certfile"] == mod.SSL_CERTFILE
