from collections.abc import Sequence

from .._internal._native import ColumnElement, delete, insert
from .._internal._options import POPULATE_EXISTING, RENDER_NULLS
from .._internal.queries import update_stmt
from ..orm import Model
from ._base import ColumnRef, ModelRepo


class ReturningRepo[T: Model](ModelRepo[T]):
    """Execute writes with native row-returning DML."""

    async def create(self, row: T) -> T:
        stmt = insert(self.model).values(row.asrow()).returning(self.model)
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def create_many(self, rows: Sequence[T]) -> Sequence[T]:
        if not rows:
            return []
        stmt = insert(self.model).returning(self.model)
        result = await self.db.scalars(
            stmt, [row.asrow() for row in rows], execution_options=RENDER_NULLS
        )
        return result.all()

    async def update_where(
        self, condition: ColumnElement[bool], change: T
    ) -> Sequence[T]:
        stmt = update_stmt(self.model, condition, change).returning(self.model)
        result = await self.db.scalars(stmt, execution_options=POPULATE_EXISTING)
        return result.all()

    async def update_by_key(self, key: ColumnRef, value: object, change: T) -> T | None:
        stmt = update_stmt(self.model, key == value, change).returning(self.model)
        result = await self.db.execute(stmt, execution_options=POPULATE_EXISTING)
        return result.scalar_one_or_none()

    async def update_by_keys(
        self, key: ColumnRef, keys: Sequence[object], change: T
    ) -> Sequence[T]:
        rows = await self.update_where(key.in_(keys), change)
        return rows

    async def delete_where(self, condition: ColumnElement[bool]) -> Sequence[T]:
        stmt = delete(self.model).where(condition).returning(self.model)
        result = await self.db.scalars(stmt)
        return result.all()

    async def delete_by_key(self, key: ColumnRef, value: object) -> T | None:
        stmt = delete(self.model).where(key == value).returning(self.model)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_by_keys(
        self, key: ColumnRef, keys: Sequence[object]
    ) -> Sequence[T]:
        rows = await self.delete_where(key.in_(keys))
        return rows
