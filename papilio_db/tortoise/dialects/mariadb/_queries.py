from typing import cast

from ...context import DBClient
from ...context._native import SQLClient
from .._native import Column, QueryBuilder, parameterized


async def upsert(db: DBClient, stmt: QueryBuilder, /, *update: Column) -> int:
    """Use the native MariaDB VALUES expression for a parameterized insert."""
    if not update:
        raise ValueError("An upsert requires at least one update column.")
    sql, params = parameterized(db, stmt)
    names = ("`" + column.name.replace("`", "``") + "`" for column in update)
    assignments = ", ".join(f"{name} = VALUES({name})" for name in names)
    sql = f"{sql} ON DUPLICATE KEY UPDATE {assignments}"
    client = cast(SQLClient[object], db)
    count, _ = await client.execute_query(sql, params)
    return count
