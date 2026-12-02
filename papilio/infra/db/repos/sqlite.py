"""Explicit sqlite repository; declare table on your subclass."""

from collections.abc import Mapping, Sequence
from typing import Any, cast

from sqlalchemy import column, delete, insert, literal, update, values
from sqlalchemy.dialects.sqlite import Insert
from sqlalchemy.dialects.sqlite import insert as dialect_insert
from sqlalchemy.sql.dml import Update
from sqlalchemy.sql.elements import ColumnClause
from sqlalchemy.sql.selectable import CTE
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
from papilio.infra.db.repos.contracts.sqlite import (
    SQLiteIdRepoContract,
    SQLiteReaderContract,
    SQLiteRecordRepoContract,
    SQLiteRepoContract,
    SQLiteTimedRepoContract,
)
from papilio.infra.db.uow import SQLiteUnitOfWork


class SQLiteReader(Reader[SQLiteUnitOfWork], SQLiteReaderContract):
    """Table-independent base for SQLite joins, aggregates and reports."""

    def __init__(self, uow: SQLiteUnitOfWork) -> None:
        super().__init__(uow)


class SQLiteRepo[T: Model](Repo[T, SQLiteUnitOfWork], SQLiteRepoContract[T]):
    def __init__(self, uow: SQLiteUnitOfWork):
        super().__init__(uow)

    def _upsert_stmt(
        self,
        row: Mapping[str, Any],
        *,
        conflict_columns: Sequence[ColumnClause[Any]],
        update_columns: Sequence[ColumnClause[Any]],
        changes: Mapping[ColumnClause[Any], Any] | None = None,
    ) -> Insert:
        """Build one native upsert without RETURNING or execution."""
        stmt = dialect_insert(self.model).values(row)
        assignments = {
            field: stmt.excluded[field.key] for field in update_columns
        }
        assignments.update(changes or {})
        stmt = stmt.on_conflict_do_update(
            index_elements=list(conflict_columns), set_=assignments
        )
        return stmt

    def _bulk_upsert_stmt(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        insert_columns: Mapping[str, ColumnClause[Any]],
        conflict_columns: Sequence[ColumnClause[Any]],
        update_columns: Sequence[ColumnClause[Any]],
        changes: Mapping[ColumnClause[Any], Any] | None = None,
    ) -> Insert:
        """Build a batch using only the supplied insertion columns."""
        stmt = dialect_insert(self.model).values(
            [
                {field: row[name] for name, field in insert_columns.items()}
                for row in rows
            ]
        )
        assignments = {
            field: stmt.excluded[field.key] for field in update_columns
        }
        assignments.update(changes or {})
        stmt = stmt.on_conflict_do_update(
            index_elements=list(conflict_columns), set_=assignments
        )
        return stmt

    async def upsert(
        self,
        data: T,
        *,
        conflict_columns: Sequence[ColumnClause[Any]],
        update_columns: Sequence[ColumnClause[Any]],
        changes: Mapping[ColumnClause[Any], Any] | None = None,
    ) -> T:
        stmt = self._upsert_stmt(
            data.to_row(),
            conflict_columns=conflict_columns,
            update_columns=update_columns,
            changes=changes,
        )
        stmt = stmt.returning(self.model).execution_options(
            populate_existing=True
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one()

    async def bulk_upsert(
        self,
        data: Sequence[T],
        *,
        insert_columns: Mapping[str, ColumnClause[Any]],
        conflict_columns: Sequence[ColumnClause[Any]],
        update_columns: Sequence[ColumnClause[Any]],
        changes: Mapping[ColumnClause[Any], Any] | None = None,
    ) -> Sequence[T]:
        stmt = self._bulk_upsert_stmt(
            [item.to_row() for item in data],
            insert_columns=insert_columns,
            conflict_columns=conflict_columns,
            update_columns=update_columns,
            changes=changes,
        )
        stmt = stmt.returning(self.model).execution_options(
            populate_existing=True
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    def _values_grid(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        columns: Mapping[str, ColumnClause[Any]],
        name: str = "incoming",
    ) -> CTE:
        """Build a typed input relation using explicit input names/columns."""
        grid = values(
            *(column(key, field.type) for key, field in columns.items())
        ).data(
            [
                tuple(
                    literal(row[key], field.type)
                    for key, field in columns.items()
                )
                for row in rows
            ]
        )
        return grid.cte(name)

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


class SQLiteIdRepo[T: IdModel](
    SQLiteRepo[T],
    IdRepo[T, SQLiteUnitOfWork],
    SQLiteIdRepoContract[T],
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
        stmt = update(self.model).where(col(self.model.id) == grid.c.id)
        stmt = stmt.values(
            {field: grid.c[key] for key, field in update_columns.items()}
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


class SQLiteTimedRepo[T: TimedModel](
    SQLiteRepo[T],
    TimedRepo[T, SQLiteUnitOfWork],
    SQLiteTimedRepoContract[T],
):
    pass


class SQLiteRecordRepo[T: Record](
    SQLiteIdRepo[T],
    SQLiteTimedRepo[T],
    RecordRepo[T, SQLiteUnitOfWork],
    SQLiteRecordRepoContract[T],
):
    pass
