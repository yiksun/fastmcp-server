# -*- coding: utf-8 -*-
"""配置文件 - 存放静态文件路径等"""

import os

# 项目根目录 (src/mcp 的父父目录)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 数据库路径
DATABASE_PATH = os.path.join(BASE_DIR, "database", "web_accounting_system.db")

# SSL 证书路径
SSL_KEYFILE = os.path.join(BASE_DIR, "www.161985.xyz.key")
SSL_CERTFILE = os.path.join(BASE_DIR, "www.161985.xyz.pem")

# 服务器配置
HOST = "0.0.0.0"
PORT = 8080
