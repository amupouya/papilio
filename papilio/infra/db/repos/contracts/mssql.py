"""MSSQL repository capabilities and exact native result types."""

from abc import abstractmethod
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy.sql.dml import Update
from sqlalchemy.sql.elements import ColumnClause
from sqlalchemy.sql.selectable import Values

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
from papilio.infra.db.uow import MSSQLUnitOfWork


class MSSQLReaderContract(ReaderContract[MSSQLUnitOfWork]):
    @abstractmethod
    def __init__(self, uow: MSSQLUnitOfWork) -> None: ...


class MSSQLRepoContract[T: Model](RepoContract[T]):
    @abstractmethod
    async def create(self, data: T) -> T: ...

    @abstractmethod
    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]: ...

    @abstractmethod
    def __init__(self, uow: MSSQLUnitOfWork) -> None: ...

    @abstractmethod
    def _values_grid(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        columns: Mapping[str, ColumnClause[Any]],
        name: str = "incoming",
    ) -> Values: ...


class MSSQLIdRepoContract[T: IdModel](MSSQLRepoContract[T], IdRepoContract[T]):
    @abstractmethod
    async def remove_by_id(self, id: int) -> T | None: ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]: ...

    @abstractmethod
    async def update_by_id(
        self, id: int, changes: Mapping[str, Any]
    ) -> T | None: ...

    @abstractmethod
    async def update_by_ids(
        self, ids: Sequence[int], changes: Mapping[str, Any]
    ) -> Sequence[T]: ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> T | None: ...

    @abstractmethod
    async def bulk_update(
        self,
        data: Sequence[T],
        *,
        update_columns: Mapping[str, ColumnClause[Any]],
    ) -> Sequence[T]: ...

    @abstractmethod
    def _bulk_update_stmt(
        self,
        data: Sequence[T],
        *,
        update_columns: Mapping[str, ColumnClause[Any]],
    ) -> Update: ...


class MSSQLTimedRepoContract[T: TimedModel](
    MSSQLRepoContract[T], TimedRepoContract[T]
): ...


class MSSQLRecordRepoContract[T: Record](
    MSSQLIdRepoContract[T],
    MSSQLTimedRepoContract[T],
    RecordRepoContract[T],
): ...
