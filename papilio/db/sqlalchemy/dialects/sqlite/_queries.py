from collections.abc import Sequence
from typing import Any

from ..._internal._native import InstrumentedAttribute
from ..._internal.queries import column_key, upsert_rows
from ...orm import Model
from ._native import native


def upsert[T: Model](
    model: type[T],
    row: T,
    *,
    keys: Sequence[InstrumentedAttribute[Any]],
    update: Sequence[InstrumentedAttribute[Any]],
) -> native.Insert:
    """Build a SQLite insert-or-update statement for one model."""
    return upsert_many(model, [row], keys=keys, update=update)


def upsert_many[T: Model](
    model: type[T],
    rows: Sequence[T],
    *,
    keys: Sequence[InstrumentedAttribute[Any]],
    update: Sequence[InstrumentedAttribute[Any]],
) -> native.Insert:
    """Build one SQLite upsert for models with the same assigned fields."""
    stmt = native.insert(model).values(upsert_rows(rows))
    return stmt.on_conflict_do_update(
        index_elements=keys,
        set_={field: stmt.excluded[column_key(field)] for field in update},
    )
