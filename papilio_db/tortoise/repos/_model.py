from collections.abc import Sequence
from types import get_original_bases
from typing import cast, get_args, get_origin

from ..orm import Model, Q


class Repo[T: Model]:
    """Run native operations for the model selected when the subclass is declared."""

    model: type[T]

    def __init_subclass__(cls, *, model: type[T] | None = None) -> None:
        super().__init_subclass__()
        if model is not None:
            cls.model = model
            return
        for base in get_original_bases(cls):
            origin: object = get_origin(base)
            if not isinstance(origin, type) or not issubclass(origin, Repo):
                continue
            args: tuple[object, ...] = get_args(base)
            if (
                len(args) == 1
                and isinstance(args[0], type)
                and issubclass(args[0], Model)
            ):
                cls.model = cast(type[T], args[0])
                return
        if not cls.__type_params__ and not hasattr(cls, "model"):
            raise TypeError(f"Bind a Tortoise model when declaring {cls.__name__}.")

    async def get_where(self, condition: Q, /) -> T | None:
        stmt = self.model.filter(condition).get_or_none()
        row = await stmt
        return row

    async def find_where(self, condition: Q, /) -> list[T]:
        stmt = self.model.filter(condition)
        rows = await stmt
        return rows

    async def get_by_pk(self, pk: object, /) -> T | None:
        row = await self.get_where(Q(pk=pk))
        return row

    async def get_by_pks(self, pks: Sequence[object], /) -> list[T]:
        rows = await self.find_where(Q(pk__in=pks))
        return rows

    async def create(self, row: T, /) -> T:
        await row.save(force_create=True)
        return row

    async def create_many(
        self, rows: Sequence[T], /, *, batch_size: int | None = None
    ) -> int:
        """Return the number of submitted rows after a successful ordinary insert."""
        if rows:
            stmt = self.model.bulk_create(rows, batch_size=batch_size)
            await stmt
        return len(rows)

    async def update_where(self, condition: Q, /, **change: object) -> int:
        if not change:
            raise ValueError("An update requires at least one field.")
        stmt = self.model.filter(condition).update(**change)
        count = await stmt
        return count

    async def update_by_pk(self, pk: object, /, **change: object) -> int:
        count = await self.update_where(Q(pk=pk), **change)
        return count

    async def update_by_pks(self, pks: Sequence[object], /, **change: object) -> int:
        count = await self.update_where(Q(pk__in=pks), **change)
        return count

    async def update_many(
        self,
        rows: Sequence[T],
        /,
        *,
        fields: Sequence[str],
        batch_size: int | None = None,
    ) -> int:
        if not fields:
            raise ValueError("An update requires at least one field.")
        stmt = self.model.bulk_update(rows, fields, batch_size=batch_size)
        count = await stmt
        return count

    async def delete_where(self, condition: Q, /) -> int:
        stmt = self.model.filter(condition).delete()
        count = await stmt
        return count

    async def delete_by_pk(self, pk: object, /) -> int:
        count = await self.delete_where(Q(pk=pk))
        return count

    async def delete_by_pks(self, pks: Sequence[object], /) -> int:
        count = await self.delete_where(Q(pk__in=pks))
        return count
