from collections.abc import Sequence
from typing import Any

from ..._internal._native import InstrumentedAttribute
from ..._internal.queries import column_key, upsert_rows
from ...orm import Model
from ._native import native


def upsert[T: Model](
    model: type[T], row: T, *, update: Sequence[InstrumentedAttribute[Any]]
) -> native.Insert:
    """Build a MySQL or MariaDB insert-or-update statement for one model."""
    return upsert_many(model, [row], update=update)


def upsert_many[T: Model](
    model: type[T], rows: Sequence[T], *, update: Sequence[InstrumentedAttribute[Any]]
) -> native.Insert:
    """Build one insert with native ON DUPLICATE KEY UPDATE."""
    stmt = native.insert(model).values(upsert_rows(rows))
    names = (column_key(field) for field in update)
    return stmt.on_duplicate_key_update({name: stmt.inserted[name] for name in names})
