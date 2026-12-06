from collections.abc import Sequence
from typing import Any, cast

from .._internal._native import ColumnElement, InstrumentedAttribute
from ..orm import Model
from ._model import Repo
from ._returning import ReturningRepo


def id_column(model: type[Model]) -> ColumnElement[Any]:
    column: object = getattr(model, "id", None)
    if not isinstance(column, InstrumentedAttribute):
        raise TypeError(f"{model.__name__} requires a mapped id column.")
    return cast(InstrumentedAttribute[Any], column).expression


class IdRepo[T: Model](Repo[T]):
    """Add shortcuts for models with a mapped ``id`` column."""

    id_column: ColumnElement[Any]

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        if hasattr(cls, "model"):
            cls.id_column = id_column(cls.model)

    async def get_by_id(self, id: object) -> T | None:
        row = await self.get_by_key(self.id_column, id)
        return row

    async def get_by_ids(self, ids: Sequence[object]) -> Sequence[T]:
        rows = await self.get_by_keys(self.id_column, ids)
        return rows

    async def update_by_id(self, id: object, change: T) -> int:
        count = await self.update_by_key(self.id_column, id, change)
        return count

    async def update_by_ids(self, ids: Sequence[object], change: T) -> int:
        count = await self.update_by_keys(self.id_column, ids, change)
        return count

    async def delete_by_id(self, id: object) -> int:
        count = await self.delete_by_key(self.id_column, id)
        return count

    async def delete_by_ids(self, ids: Sequence[object]) -> int:
        count = await self.delete_by_keys(self.id_column, ids)
        return count


class ReturningIdRepo[T: Model](ReturningRepo[T]):
    """Add single and bulk shortcuts for row-returning writes with a mapped id."""

    id_column: ColumnElement[Any]

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        if hasattr(cls, "model"):
            cls.id_column = id_column(cls.model)

    async def get_by_id(self, id: object) -> T | None:
        row = await self.get_by_key(self.id_column, id)
        return row

    async def get_by_ids(self, ids: Sequence[object]) -> Sequence[T]:
        rows = await self.get_by_keys(self.id_column, ids)
        return rows

    async def update_by_id(self, id: object, change: T) -> T | None:
        row = await self.update_by_key(self.id_column, id, change)
        return row

    async def update_by_ids(self, ids: Sequence[object], change: T) -> Sequence[T]:
        rows = await self.update_by_keys(self.id_column, ids, change)
        return rows

    async def delete_by_id(self, id: object) -> T | None:
        row = await self.delete_by_key(self.id_column, id)
        return row

    async def delete_by_ids(self, ids: Sequence[object]) -> Sequence[T]:
        rows = await self.delete_by_keys(self.id_column, ids)
        return rows
