"""Explicit oracle repository; declare table on your subclass."""

from collections.abc import Mapping, Sequence
from typing import Any, cast

from sqlalchemy import (
    delete,
    insert,
    literal,
    select,
    tuple_,
    union_all,
    update,
)
from sqlalchemy.sql.dml import Update
from sqlalchemy.sql.elements import ColumnClause
from sqlalchemy.sql.selectable import Subquery
from sqlmodel import col

from papilio.infra.db.models import (
    IdModel,
    Model,
    Record,
    TimedModel,
)
from papilio.infra.db.repos.base import (
    IdRepo,
    Reader,
    RecordRepo,
    Repo,
    TimedRepo,
)
from papilio.infra.db.repos.contracts.oracle import (
    OracleIdRepoContract,
    OracleReaderContract,
    OracleRecordRepoContract,
    OracleRepoContract,
    OracleTimedRepoContract,
)
from papilio.infra.db.uow import OracleUnitOfWork


class OracleReader(Reader[OracleUnitOfWork], OracleReaderContract):
    """Table-independent base for Oracle joins, aggregates and reports."""

    def __init__(self, uow: OracleUnitOfWork) -> None:
        super().__init__(uow)


class OracleRepo[T: Model](Repo[T, OracleUnitOfWork], OracleRepoContract[T]):
    def __init__(self, uow: OracleUnitOfWork):
        super().__init__(uow)

    def _values_grid(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        columns: Mapping[str, ColumnClause[Any]],
        name: str = "incoming",
    ) -> Subquery:
        """Build a typed input relation using explicit input names/columns."""
        return union_all(
            *(
                select(
                    *(
                        literal(row[key], field.type).label(key)
                        for key, field in columns.items()
                    )
                )
                for row in rows
            )
        ).subquery(name)

    async def create(self, data: T) -> T:
        stmt = insert(self.model).values(data.to_row()).returning(self.model)
        result = await self.uow.execute(stmt)
        return result.scalar_one()

    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        if not data:
            return []
        stmt = (
            insert(self.model)
            .returning(self.model)
            .execution_options(render_nulls=True)
        )
        result = await self.uow.execute(stmt, [item.to_row() for item in data])
        return result.scalars().all()


class OracleIdRepo[T: IdModel](
    OracleRepo[T],
    IdRepo[T, OracleUnitOfWork],
    OracleIdRepoContract[T],
):
    async def remove_by_id(self, id: int) -> T | None:
        stmt = (
            delete(self.model)
            .where(col(self.model.id) == id)
            .returning(self.model)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        stmt = (
            delete(self.model)
            .where(col(self.model.id).in_(ids))
            .returning(self.model)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def update_by_id(
        self, id: int, changes: Mapping[str, Any]
    ) -> T | None:
        stmt = (
            update(self.model)
            .where(col(self.model.id) == id)
            .values(**changes)
            .returning(self.model)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def update_by_ids(
        self, ids: Sequence[int], changes: Mapping[str, Any]
    ) -> Sequence[T]:
        stmt = (
            update(self.model)
            .where(col(self.model.id).in_(ids))
            .values(**changes)
            .returning(self.model)
            .execution_options(
                populate_existing=True, synchronize_session=False
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def update_row_by_id(self, id: int, data: T) -> T | None:
        return await self.update_by_id(id, data.to_changes())

    def _bulk_update_stmt(
        self,
        data: Sequence[T],
        *,
        update_columns: Mapping[str, ColumnClause[Any]],
    ) -> Update:
        """Build UPDATE without a result shape or execution policy."""
        grid = self._values_grid(
            [item.to_row() for item in data],
            columns={
                "id": cast(ColumnClause[Any], col(self.model.id)),
                **update_columns,
            },
        )
        incoming = (
            select(*(grid.c[key] for key in update_columns))
            .where(grid.c.id == col(self.model.id))
            .correlate(self.model)
        )
        stmt = update(self.model).where(
            col(self.model.id).in_([item.id for item in data])
        )
        stmt = stmt.values(
            {tuple_(*update_columns.values()): incoming.scalar_subquery()}
        )
        return stmt

    async def bulk_update(
        self,
        data: Sequence[T],
        *,
        update_columns: Mapping[str, ColumnClause[Any]],
    ) -> Sequence[T]:
        """Update a nonempty batch with unique IDs and explicit columns."""
        stmt = self._bulk_update_stmt(data, update_columns=update_columns)
        stmt = stmt.returning(self.model).execution_options(
            populate_existing=True, synchronize_session=False
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()


class OracleTimedRepo[T: TimedModel](
    OracleRepo[T],
    TimedRepo[T, OracleUnitOfWork],
    OracleTimedRepoContract[T],
):
    pass


class OracleRecordRepo[T: Record](
    OracleIdRepo[T],
    OracleTimedRepo[T],
    RecordRepo[T, OracleUnitOfWork],
    OracleRecordRepoContract[T],
):
    pass
