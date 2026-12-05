from typing import Any

from ._native import DDLCompiler, ExecutableDDLElement, compiles


class CreateExtension(ExecutableDDLElement):
    """Build a PostgreSQL extension statement for an application migration."""

    def __init__(
        self, name: str, *, schema: str | None = None, if_not_exists: bool = True
    ) -> None:
        self.name = name
        self.schema = schema
        self.if_not_exists = if_not_exists


def _compile_extension(
    statement: CreateExtension, compiler: DDLCompiler, **kwargs: Any
) -> str:
    quote = compiler.preparer.quote_identifier
    clause = " IF NOT EXISTS" if statement.if_not_exists else ""
    sql = f"CREATE EXTENSION{clause} {quote(statement.name)}"
    if statement.schema is not None:
        sql += f" WITH SCHEMA {quote(statement.schema)}"
    return sql


compiles(CreateExtension, "postgresql")(_compile_extension)
