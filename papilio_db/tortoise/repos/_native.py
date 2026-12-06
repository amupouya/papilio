from typing import Protocol, cast

from pypika_tortoise.queries import QueryBuilder
from tortoise import query_api
from tortoise.query_api import QueryResult

from ..context import DBClient


class _QueryAPI(Protocol):
    async def execute_pypika(
        self,
        query: QueryBuilder,
        *,
        using_db: DBClient | None = None,
    ) -> QueryResult[dict[str, object]]: ...


_query_api = cast(_QueryAPI, query_api)
execute_pypika = _query_api.execute_pypika

__all__ = ["QueryResult", "execute_pypika"]
