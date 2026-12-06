from datetime import datetime
from typing import cast

from ._connection import current_db
from ._native import DBClient, SQLClient

_CLOCKS = {
    "mssql": "SELECT CONCAT(CONVERT(varchar(27), SYSUTCDATETIME(), 126), 'Z') AS stamp",
    "mysql": "SELECT DATE_FORMAT(UTC_TIMESTAMP(6), '%Y-%m-%dT%H:%i:%s.%fZ') AS stamp",
    "oracle": (
        "SELECT TO_CHAR(SYS_EXTRACT_UTC(SYSTIMESTAMP), "
        """'YYYY-MM-DD"T"HH24:MI:SS.FF6"Z"') AS "stamp" FROM DUAL"""
    ),
    "postgres": (
        "SELECT TO_CHAR(CURRENT_TIMESTAMP AT TIME ZONE 'UTC', "
        """'YYYY-MM-DD"T"HH24:MI:SS.US"Z"') AS stamp"""
    ),
    "sqlite": "SELECT STRFTIME('%Y-%m-%dT%H:%M:%fZ', 'now') AS stamp",
}


async def ping(db: DBClient | None = None) -> bool:
    """Check that the selected connection can execute a statement."""
    db = db if db is not None else current_db()
    sql = "SELECT 1 FROM DUAL" if db.capabilities.dialect == "oracle" else "SELECT 1"
    client = cast(SQLClient[object], db)
    await client.execute_query(sql)
    return True


async def now(db: DBClient | None = None) -> datetime:
    """Read the database clock as a timezone-aware UTC datetime."""
    db = db if db is not None else current_db()
    sql = _CLOCKS[db.capabilities.dialect]
    client = cast(SQLClient[str], db)
    rows = await client.execute_query_dict(sql)
    return datetime.fromisoformat(rows[0]["stamp"])
