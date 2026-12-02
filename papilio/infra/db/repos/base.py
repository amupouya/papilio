"""Implemented SQL behavior shared by the backend repository families.

Native writes and their protected builders belong to backend contracts.
"""

from collections.abc import AsyncIterator, Sequence
from datetime import datetime

from sqlalchemy import select
from sqlmodel import col

from papilio.infra.db.models import (
    IdModel,
    Model,
    Record,
    TimedModel,
)
from papilio.infra.db.repos.contracts.base import (
    IdRepoContract,
    ReaderContract,
    RecordRepoContract,
    RepoContract,
    TimedRepoContract,
)
from papilio.infra.db.tools.read import fetch_page, stream
from papilio.infra.db.uow import UnitOfWork
from papilio.schemas.results import PagedType


class Reader[U: UnitOfWork](ReaderContract[U]):
    def __init__(self, uow: U) -> None:
        self.uow = uow


class Repo[T: Model, U: UnitOfWork](RepoContract[T]):
    def __init__(self, uow: U) -> None:
        self.uow = uow

    async def get_all(self) -> Sequence[T]:
        stmt = select(self.model)
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    def get_all_stream(self, batch_size: int = 100) -> AsyncIterator[T]:
        stmt = select(self.model)
        return stream(self.uow, stmt, batch_size=batch_size)


class IdRepo[T: IdModel, U: UnitOfWork](Repo[T, U], IdRepoContract[T]):
    async def get_by_id(self, id: int) -> T | None:
        stmt = select(self.model).where(col(self.model.id) == id)
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        stmt = select(self.model).where(col(self.model.id).in_(ids))
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def get_paged(self, limit: int, offset: int = 0) -> PagedType[T]:
        stmt = select(self.model).order_by(col(self.model.id))
        return await fetch_page(self.uow, stmt, limit=limit, offset=offset)


class TimedRepo[T: TimedModel, U: UnitOfWork](
    Repo[T, U], TimedRepoContract[T]
):
    def _time_query(self):
        return select(self.model).order_by(col(self.model.created_at))

    def _stream_time(self, condition, batch_size: int) -> AsyncIterator[T]:
        stmt = self._time_query().where(condition)
        return stream(self.uow, stmt, batch_size=batch_size)

    async def _page_time(
        self, condition, limit: int, offset: int
    ) -> PagedType[T]:
        stmt = self._time_query().where(condition)
        return await fetch_page(self.uow, stmt, limit=limit, offset=offset)

    def get_stream_range(
        self, start: datetime, end: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]:
        condition = col(self.model.created_at).between(start, end)
        return self._stream_time(condition, batch_size)

    async def get_paged_range(
        self, start: datetime, end: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]:
        condition = col(self.model.created_at).between(start, end)
        return await self._page_time(condition, limit, offset)

    def get_stream_gt(
        self, start: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]:
        condition = col(self.model.created_at) > start
        return self._stream_time(condition, batch_size)

    async def get_paged_gt(
        self, start: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]:
        condition = col(self.model.created_at) > start
        return await self._page_time(condition, limit, offset)

    def get_stream_ge(
        self, start: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]:
        condition = col(self.model.created_at) >= start
        return self._stream_time(condition, batch_size)

    async def get_paged_ge(
        self, start: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]:
        condition = col(self.model.created_at) >= start
        return await self._page_time(condition, limit, offset)

    def get_stream_lt(
        self, end: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]:
        condition = col(self.model.created_at) < end
        return self._stream_time(condition, batch_size)

    async def get_paged_lt(
        self, end: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]:
        condition = col(self.model.created_at) < end
        return await self._page_time(condition, limit, offset)

    def get_stream_le(
        self, end: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]:
        condition = col(self.model.created_at) <= end
        return self._stream_time(condition, batch_size)

    async def get_paged_le(
        self, end: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]:
        condition = col(self.model.created_at) <= end
        return await self._page_time(condition, limit, offset)


class RecordRepo[T: Record, U: UnitOfWork](
    IdRepo[T, U],
    TimedRepo[T, U],
    RecordRepoContract[T],
):
    def _time_query(self):
        return select(self.model).order_by(
            col(self.model.created_at), col(self.model.id)
        )
