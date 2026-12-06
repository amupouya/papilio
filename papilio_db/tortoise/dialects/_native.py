from typing import Protocol

from pypika_tortoise.context import SqlContext
from pypika_tortoise.dialects.mssql import MSSQLQuery
from pypika_tortoise.dialects.mysql import MySQLQuery
from pypika_tortoise.dialects.oracle import OracleQuery
from pypika_tortoise.dialects.postgresql import PostgreSQLQuery, PostgreSQLQueryBuilder
from pypika_tortoise.dialects.sqlite import SQLLiteQuery as SQLiteQuery
from pypika_tortoise.dialects.sqlite import SQLLiteQueryBuilder as SQLiteQueryBuilder
from pypika_tortoise.queries import QueryBuilder, Table
from pypika_tortoise.terms import Field as Column

from ..context import DBClient

__all__ = [
    "Column",
    "MSSQLQuery",
    "MySQLQuery",
    "OracleQuery",
    "PostgreSQLQuery",
    "PostgreSQLQueryBuilder",
    "QueryBuilder",
    "SQLiteQuery",
    "SQLiteQueryBuilder",
    "Table",
    "parameterized",
]


class _ParameterizedQuery(Protocol):
    def get_parameterized_sql(
        self, ctx: SqlContext | None = None
    ) -> tuple[str, list[object]]: ...


def parameterized(db: DBClient, query: _ParameterizedQuery) -> tuple[str, list[object]]:
    return query.get_parameterized_sql(db.query_class.SQL_CONTEXT)
