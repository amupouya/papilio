from collections.abc import Sequence
from typing import Any

from ..._internal._native import InstrumentedAttribute
from ..._internal._options import POPULATE_EXISTING
from ...orm import Model
from ...repos._returning import ReturningRepo
from ._queries import update_from_values, upsert, upsert_many


class Repo[T: Model](ReturningRepo[T]):
    """Read and write models with PostgreSQL's native RETURNING clause."""

    async def update_many(
        self,
        rows: Sequence[T],
        *,
        keys: Sequence[InstrumentedAttribute[Any]],
        update: Sequence[InstrumentedAttribute[Any]],
    ) -> Sequence[T]:
        if not rows:
            return []
        stmt = update_from_values(self.model, rows, keys=keys, update=update)
        result = await self.db.scalars(
            stmt.returning(self.model), execution_options=POPULATE_EXISTING
        )
        return result.all()

    async def upsert(
        self,
        row: T,
        *,
        keys: Sequence[InstrumentedAttribute[Any]],
        update: Sequence[InstrumentedAttribute[Any]],
    ) -> T:
        stmt = upsert(self.model, row, keys=keys, update=update).returning(self.model)
        result = await self.db.execute(stmt, execution_options=POPULATE_EXISTING)
        return result.scalar_one()

    async def upsert_many(
        self,
        rows: Sequence[T],
        *,
        keys: Sequence[InstrumentedAttribute[Any]],
        update: Sequence[InstrumentedAttribute[Any]],
    ) -> Sequence[T]:
        if not rows:
            return []
        stmt = upsert_many(self.model, rows, keys=keys, update=update)
        result = await self.db.scalars(
            stmt.returning(self.model), execution_options=POPULATE_EXISTING
        )
        return result.all()
