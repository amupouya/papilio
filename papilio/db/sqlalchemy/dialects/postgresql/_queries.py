from collections.abc import Sequence
from typing import Any

from ..._internal._native import InstrumentedAttribute, Update
from ..._internal._native import update as sql_update
from ..._internal.queries import column_key, upsert_rows, values_grid
from ...orm import Model
from ._native import native


def update_from_values[T: Model](
    model: type[T],
    rows: Sequence[T],
    *,
    keys: Sequence[InstrumentedAttribute[Any]],
    update: Sequence[InstrumentedAttribute[Any]],
) -> Update:
    """Build one update with a different value set for each matching key."""
    if not keys or not update:
        raise ValueError("An update from values requires key and update columns.")
    grid = values_grid(rows, *keys, *update)
    return (
        sql_update(model)
        .where(*(field == grid.c[field.key] for field in keys))
        .values({field: grid.c[field.key] for field in update})
    )


def upsert[T: Model](
    model: type[T],
    row: T,
    *,
    keys: Sequence[InstrumentedAttribute[Any]],
    update: Sequence[InstrumentedAttribute[Any]],
) -> native.Insert:
    """Build a PostgreSQL insert-or-update statement for one model."""
    return upsert_many(model, [row], keys=keys, update=update)


def upsert_many[T: Model](
    model: type[T],
    rows: Sequence[T],
    *,
    keys: Sequence[InstrumentedAttribute[Any]],
    update: Sequence[InstrumentedAttribute[Any]],
) -> native.Insert:
    """Build one PostgreSQL upsert for models with the same assigned fields."""
    stmt = native.insert(model).values(upsert_rows(rows))
    return stmt.on_conflict_do_update(
        index_elements=keys,
        set_={field: stmt.excluded[column_key(field)] for field in update},
    )
