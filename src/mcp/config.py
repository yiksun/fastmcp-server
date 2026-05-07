# -*- coding: utf-8 -*-
"""Runtime configuration for the FastMCP HTTP server."""

import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULT_DATABASE_PATH = os.path.join(BASE_DIR, "database", "web_accounting_system.db")

# Tests and container deployments can override the default database location.
DATABASE_PATH = os.environ.get("DATABASE_PATH", DEFAULT_DATABASE_PATH)

SSL_KEYFILE = os.path.join(BASE_DIR, "www.161985.xyz.key")
SSL_CERTFILE = os.path.join(BASE_DIR, "www.161985.xyz.pem")

HOST = "0.0.0.0"
PORT = 8080
