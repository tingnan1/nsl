"""API、BI 导出、SQL 审计和自检共用的 MySQL 连接参数。"""

import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def mysql_config(path: Path = ENV_FILE) -> dict[str, str | int]:
    """同名进程变量优先。读取配置时不改变进程环境。"""
    values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.partition("=")
            key = key.strip()
            if sep and key.startswith("MYSQL_"):
                values.setdefault(key, value.strip())

    def get(key: str, default: str) -> str:
        return os.environ.get(key, values.get(key, default))

    return {
        "host": get("MYSQL_HOST", "127.0.0.1"),
        "port": int(get("MYSQL_PORT", "3306")),
        "user": get("MYSQL_USER", "root"),
        "password": get("MYSQL_PASSWORD", ""),
        "database": get("MYSQL_DATABASE", "tmall_analysis"),
        "charset": "utf8mb4",
    }
