from typing import Any

from .._native import Connection
from . import mariadb, mssql, mysql, postgresql, sqlite

_CONFIGURE = {
    "mariadb": mariadb.configure,
    "mssql": mssql.configure,
    "mysql": mysql.configure,
    "postgresql": postgresql.configure,
    "sqlite": sqlite.configure,
}


def configure_dialect(connection: Connection, options: dict[str, Any]) -> None:
    configure = _CONFIGURE.get(connection.dialect.name)
    if configure is not None:
        configure(connection, options)
