from .._native import Column, QueryBuilder


def upsert(stmt: QueryBuilder, /, *update: Column) -> QueryBuilder:
    """Use the MySQL 8 row alias to update the selected columns on conflict."""
    if not update:
        raise ValueError("An upsert requires at least one update column.")
    stmt = stmt.as_("papilio_inserted").on_conflict()
    for column in update:
        stmt = stmt.do_update(column)
    return stmt
