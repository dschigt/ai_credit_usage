"""MariaDB connection helper."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from config.settings import Settings


@contextmanager
def mariadb_connection(settings: Settings) -> Iterator[object]:
    """Yield a PyMySQL connection configured from environment settings."""
    try:
        import pymysql
    except ImportError as exc:  # pragma: no cover - environment guard
        raise RuntimeError("PyMySQL is required for MariaDB access") from exc

    connection = pymysql.connect(
        host=settings.database_host,
        port=settings.database_port,
        user=settings.database_user,
        password=settings.database_password,
        database=settings.database_name,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=False,
    )
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

