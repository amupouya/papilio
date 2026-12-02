"""Abstract obligations shared by every SQL repository family."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Sequence
from datetime import datetime

from papilio.infra.db.models import (
    IdModel,
    Model,
    Record,
    TimedModel,
)
from papilio.infra.db.uow import UnitOfWork
from papilio.schemas.results import PagedType


class ReaderContract[U: UnitOfWork](ABC):
    """Execution context for readers that own no single table or entity.

    Readers define their own joins, aggregates and report result types.
    """

    uow: U

    @abstractmethod
    def __init__(self, uow: U) -> None: ...


class RepoContract[T: Model](ABC):
    model: type[T]

    @abstractmethod
    async def get_all(self) -> Sequence[T]: ...

    @abstractmethod
    def get_all_stream(self, batch_size: int = 100) -> AsyncIterator[T]: ...


class IdRepoContract[T: IdModel](RepoContract[T]):
    @abstractmethod
    async def get_by_id(self, id: int) -> T | None: ...

    @abstractmethod
    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[T]: ...

    @abstractmethod
    async def get_paged(self, limit: int, offset: int = 0) -> PagedType[T]: ...


class TimedRepoContract[T: TimedModel](RepoContract[T]):
    @abstractmethod
    def get_stream_range(
        self, start: datetime, end: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]: ...

    @abstractmethod
    async def get_paged_range(
        self, start: datetime, end: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]: ...

    @abstractmethod
    def get_stream_gt(
        self, start: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]: ...

    @abstractmethod
    async def get_paged_gt(
        self, start: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]: ...

    @abstractmethod
    def get_stream_ge(
        self, start: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]: ...

    @abstractmethod
    async def get_paged_ge(
        self, start: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]: ...

    @abstractmethod
    def get_stream_lt(
        self, end: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]: ...

    @abstractmethod
    async def get_paged_lt(
        self, end: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]: ...

    @abstractmethod
    def get_stream_le(
        self, end: datetime, batch_size: int = 100
    ) -> AsyncIterator[T]: ...

    @abstractmethod
    async def get_paged_le(
        self, end: datetime, limit: int, offset: int = 0
    ) -> PagedType[T]: ...


class RecordRepoContract[T: Record](
    IdRepoContract[T], TimedRepoContract[T]
): ...
