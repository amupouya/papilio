"""PostgreSQL SQL builders and ready-to-use repositories.

Builders accept explicit rows and columns; only public operations execute SQL.
Declare ``table`` on the application repository; callers own transactions.
"""

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any

from sqlalchemy import (
    Values,
    and_,
    column,
    delete,
    func,
    literal,
    select,
    update,
    values,
)
from sqlalchemy.dialects.postgresql import Insert, insert
from sqlalchemy.sql import ColumnElement
from sqlalchemy.sql.dml import Update
from sqlalchemy.sql.elements import ColumnClause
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
from papilio.infra.db.repos.contracts.postgresql import (
    PGIdRepoContract,
    PGReaderContract,
    PGRecordRepoContract,
    PGRepoContract,
    PGTimedRepoContract,
)
from papilio.infra.db.tools.read import (
    fetch_page,
    stream,
)
from papilio.infra.db.uow import PGUnitOfWork
from papilio.schemas.results import PagedType


class PGReader(Reader[PGUnitOfWork], PGReaderContract):
    """Table-independent base for PostgreSQL joins, aggregates and reports."""

    def __init__(self, uow: PGUnitOfWork) -> None:
        super().__init__(uow)


class PGRepo[T: Model](Repo[T, PGUnitOfWork], PGRepoContract[T]):
    def __init__(self, uow: PGUnitOfWork):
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
        stmt = insert(self.model).values(row)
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
        stmt = insert(self.model).values(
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
        columns: Sequence[ColumnClause[Any]],
        name: str = "incoming",
    ) -> Values:
        """Build a VALUES relation with exactly the supplied columns/types."""
        return values(
            *(column(field.key, field.type) for field in columns), name=name
        ).data(
            [
                tuple(literal(row[field.key], field.type) for field in columns)
                for row in rows
            ]
        )

    def _bulk_update_stmt(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        key_columns: Sequence[ColumnClause[Any]],
        update_columns: Sequence[ColumnClause[Any]],
    ) -> Update:
        """Build UPDATE FROM VALUES, including composite match keys."""
        grid = self._values_grid(rows, columns=(*key_columns, *update_columns))
        stmt = update(self.model).where(
            and_(*(field == grid.c[field.key] for field in key_columns))
        )
        stmt = stmt.values(
            {field: grid.c[field.key] for field in update_columns}
        )
        return stmt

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

    async def bulk_update(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        key_columns: Sequence[ColumnClause[Any]],
        update_columns: Sequence[ColumnClause[Any]],
    ) -> Sequence[T]:
        stmt = (
            self._bulk_update_stmt(
                rows,
                key_columns=key_columns,
                update_columns=update_columns,
            )
            .returning(self.model)
            .execution_options(
                populate_existing=True,
                synchronize_session=False,
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def get_one(self, *where: ColumnElement[bool]) -> T | None:
        """Return one row or None; raise MultipleResultsFound on ambiguity."""
        stmt = select(self.model).where(*where)
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all(self, *where: ColumnElement[bool]) -> Sequence[T]:
        stmt = select(self.model).where(*where)
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    def get_all_stream(
        self,
        batch_size: int = 100,
        *,
        where: Sequence[ColumnElement[bool]] = (),
    ) -> AsyncIterator[T]:
        stmt = select(self.model).where(*where)
        return stream(self.uow, stmt, batch_size=batch_size)

    async def exists(self, *where: ColumnElement[bool]) -> bool:
        stmt = select(select(self.model).where(*where).exists())
        result = await self.uow.execute(stmt)
        return result.scalar_one()

    async def count(self, *where: ColumnElement[bool]) -> int:
        stmt = select(func.count()).select_from(self.model).where(*where)
        result = await self.uow.execute(stmt)
        return result.scalar_one()

    async def get_page(
        self,
        *,
        order_by: Sequence[ColumnElement[Any]],
        limit: int,
        offset: int = 0,
        where: Sequence[ColumnElement[bool]] = (),
    ) -> PagedType[T]:
        stmt = select(self.model).where(*where).order_by(*order_by)
        return await fetch_page(self.uow, stmt, limit=limit, offset=offset)

    async def update(
        self,
        where: ColumnElement[bool],
        changes: Mapping[str, Any],
    ) -> Sequence[T]:
        stmt = (
            update(self.model)
            .where(where)
            .values(**changes)
            .returning(self.model)
            .execution_options(
                populate_existing=True,
                synchronize_session=False,
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()

    async def remove(self, where: ColumnElement[bool]) -> Sequence[T]:
        stmt = (
            delete(self.model)
            .where(where)
            .returning(self.model)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.uow.execute(stmt)
        return result.scalars().all()


class PGIdRepo[T: IdModel](
    PGRepo[T],
    IdRepo[T, PGUnitOfWork],
    PGIdRepoContract[T],
):
    async def get_by_id(self, id: int) -> T | None:
        return await self.get_one(col(self.model.id) == id)

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        return await self.get_all(col(self.model.id).in_(ids))

    async def get_paged(self, limit: int, offset: int = 0) -> PagedType[T]:
        return await self.get_page(
            order_by=[col(self.model.id).asc()], limit=limit, offset=offset
        )

    async def update_by_id(
        self, id: int, changes: Mapping[str, Any]
    ) -> T | None:
        stmt = (
            update(self.model)
            .where(col(self.model.id) == id)
            .values(**changes)
            .returning(self.model)
            .execution_options(
                populate_existing=True,
                synchronize_session=False,
            )
        )
        result = await self.uow.execute(stmt)
        return result.scalar_one_or_none()

    async def update_by_ids(
        self, ids: Sequence[int], changes: Mapping[str, Any]
    ) -> Sequence[T]:
        return await self.update(col(self.model.id).in_(ids), changes)

    async def update_row_by_id(self, id: int, data: T) -> T | None:
        return await self.update_by_id(id, data.to_changes())

    async def remove_by_id(self, id: int) -> T | None:
        rows = await self.remove(col(self.model.id) == id)
        return rows[0] if rows else None

    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        return await self.remove(col(self.model.id).in_(ids))


class PGTimedRepo[T: TimedModel](
    PGRepo[T],
    TimedRepo[T, PGUnitOfWork],
    PGTimedRepoContract[T],
):
    pass


class PGRecordRepo[T: Record](
    PGIdRepo[T],
    PGTimedRepo[T],
    RecordRepo[T, PGUnitOfWork],
    PGRecordRepoContract[T],
):
    pass
