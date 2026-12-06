from typing import cast

from ..context import DBClient
from ..context._native import SQLClient
from ._native import (
    Column,
    PostgreSQLQueryBuilder,
    QueryBuilder,
    SQLiteQueryBuilder,
    parameterized,
)


async def returning(
    db: DBClient, stmt: QueryBuilder, /, *columns: Column
) -> list[dict[str, object]]:
    """Fetch rows returned by a native statement on the supplied connection."""
    if columns:
        builder = cast(PostgreSQLQueryBuilder | SQLiteQueryBuilder, stmt)
        stmt = builder.returning(*columns)
    sql, params = parameterized(db, stmt)
    client = cast(SQLClient[object], db)
    rows = await client.execute_query_dict(sql, params)
    return rows
