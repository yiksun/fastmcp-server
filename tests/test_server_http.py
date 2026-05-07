import contextlib
import io
import importlib.util
import os
import shutil
import sqlite3
import stat
import sys
import uuid
from pathlib import Path

import pytest
from mcp import types as mcp_types
from starlette.testclient import TestClient


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SERVER_PATH = PROJECT_ROOT / "src" / "mcp" / "server-https.py"
SOURCE_DATABASE_PATH = PROJECT_ROOT / "database" / "web_accounting_system.db"
TEST_DATABASE_ROOT = PROJECT_ROOT / "database"


def build_test_database(root: Path) -> Path:
    database_path = root / "web_accounting_system.db"
    shutil.copyfile(SOURCE_DATABASE_PATH, database_path)
    database_path.chmod(stat.S_IWRITE | stat.S_IREAD)
    return database_path


def load_server_module(database_path: Path):
    module_name = f"server_https_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, SERVER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader

    old_database_path = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = str(database_path)
    sys.modules.pop("config", None)

    try:
        with contextlib.redirect_stdout(io.StringIO()):
            spec.loader.exec_module(module)
    finally:
        if old_database_path is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = old_database_path

    return module


def read_user_token_rows(database_path: Path) -> list[tuple[str, str, str]]:
    conn = sqlite3.connect(database_path)
    try:
        return conn.execute(
            'SELECT staff_id, token, generated_at FROM "MCP_USER_TOKEN" ORDER BY staff_id'
        ).fetchall()
    finally:
        conn.close()


@pytest.fixture
def database_path() -> Path:
    temp_root = TEST_DATABASE_ROOT / f"pytest_{uuid.uuid4().hex}"
    temp_root.mkdir(parents=True, exist_ok=True)
    try:
        yield build_test_database(temp_root)
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)


def test_startup_refreshes_user_tokens_in_database(database_path):
    mod = load_server_module(database_path)
    token_rows = read_user_token_rows(database_path)

    conn = sqlite3.connect(database_path)
    try:
        user_staff_ids = [
            row[0] for row in conn.execute('SELECT staff_id FROM "USER" ORDER BY staff_id')
        ]
    finally:
        conn.close()

    assert [row[0] for row in token_rows] == user_staff_ids
    assert all(row[1] for row in token_rows)
    assert all(row[2] for row in token_rows)
    assert mod.user_tokens == {staff_id: token for staff_id, token, _ in token_rows}


def test_startup_rotates_existing_user_tokens(database_path):
    load_server_module(database_path)
    first_tokens = {staff_id: token for staff_id, token, _ in read_user_token_rows(database_path)}

    mod = load_server_module(database_path)
    second_tokens = {
        staff_id: token for staff_id, token, _ in read_user_token_rows(database_path)
    }

    assert first_tokens.keys() == second_tokens.keys()
    assert first_tokens != second_tokens
    assert mod.user_tokens == second_tokens


def test_startup_write_failure_raises_clear_error():
    missing_database_path = (
        TEST_DATABASE_ROOT / f"pytest_missing_{uuid.uuid4().hex}" / "web_accounting_system.db"
    )

    with pytest.raises(RuntimeError) as excinfo:
        load_server_module(missing_database_path)

    assert "Failed to open SQLite database" in str(excinfo.value)
    assert str(missing_database_path) in str(excinfo.value)


def test_auth_requires_token(database_path):
    mod = load_server_module(database_path)
    with TestClient(mod.app) as client:
        response = client.get("/mcp")
    assert response.status_code == 401


def test_auth_accepts_query_token(database_path):
    mod = load_server_module(database_path)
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
        user_token = mod.user_tokens["43905765"]
        response = client.post(
            f"/mcp?token={user_token}",
            json=init,
            headers={"Accept": "application/json, text/event-stream"},
        )
    assert response.status_code != 401


def test_auth_accepts_bearer_token(database_path):
    mod = load_server_module(database_path)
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
        response = client.post(
            "/mcp",
            json=init,
            headers={
                "Authorization": f"Bearer {mod.TOKEN}",
                "Accept": "application/json, text/event-stream",
            },
        )
    assert response.status_code != 401


def test_transactions_by_user_returns_transactions(database_path):
    mod = load_server_module(database_path)
    rows = mod.get_transactions_by_user("43905765", "2026-05")
    assert isinstance(rows, list)
    assert rows
    assert all(row["type"] == -1 for row in rows)
    assert rows == sorted(rows, key=lambda row: row["date"], reverse=True)


def test_transactions_by_user_user_not_found(database_path):
    mod = load_server_module(database_path)
    assert mod.get_transactions_by_user("missing-user", "2026-05") == {"error": "User not found"}


def test_transactions_by_user_without_accounts_returns_empty_list(database_path):
    mod = load_server_module(database_path)
    assert mod.get_transactions_by_user("415713902", "2026-05") == []


def test_build_uvicorn_run_kwargs_prefers_loopback_for_local_shell(database_path, monkeypatch):
    mod = load_server_module(database_path)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr(mod, "should_enable_ssl", lambda: False)

    kwargs = mod.build_uvicorn_run_kwargs()

    assert kwargs["host"] == "127.0.0.1"
    assert kwargs["port"] == mod.PORT
    assert "ssl_keyfile" not in kwargs
    assert "ssl_certfile" not in kwargs


def test_build_uvicorn_run_kwargs_uses_config_host_for_non_interactive_shell(
    database_path, monkeypatch
):
    mod = load_server_module(database_path)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(mod, "should_enable_ssl", lambda: False)

    kwargs = mod.build_uvicorn_run_kwargs()

    assert kwargs["host"] == mod.HOST
    assert kwargs["port"] == mod.PORT


def test_build_uvicorn_run_kwargs_includes_ssl_when_cert_files_exist(database_path, monkeypatch):
    mod = load_server_module(database_path)
    monkeypatch.setattr(mod.sys.stdout, "isatty", lambda: False)
    monkeypatch.setattr(mod, "should_enable_ssl", lambda: True)

    kwargs = mod.build_uvicorn_run_kwargs()

    assert kwargs["ssl_keyfile"] == mod.SSL_KEYFILE
    assert kwargs["ssl_certfile"] == mod.SSL_CERTFILE
