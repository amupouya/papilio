from collections.abc import Sequence
from itertools import pairwise
from typing import Any, cast

from ..orm import Model
from ._native import (
    ColumnElement,
    InstrumentedAttribute,
    Update,
    Values,
    column,
    update,
    values,
)


def update_stmt[T: Model](
    model: type[T], condition: ColumnElement[bool], change: T
) -> Update:
    """Build an update using the fields present in the change model."""
    data = change.asrow()
    if not data:
        raise ValueError("An update requires at least one field.")
    return update(model).where(condition).values(data)


def values_grid(
    rows: Sequence[Model], *columns: InstrumentedAttribute[Any], name: str = "changes"
) -> Values:
    """Build a typed VALUES source from the requested fields of each model."""
    if not rows or not columns:
        raise ValueError("A VALUES grid requires rows and columns.")
    names = tuple(field.key for field in columns)
    data = [tuple(row[key] for key in names) for row in map(Model.asrow, rows)]
    return values(
        *(column(field.key, field.expression.type) for field in columns), name=name
    ).data(data)


def column_key(field: InstrumentedAttribute[Any]) -> str:
    # The table column key can differ from the mapped attribute name.
    return cast(str, field.expression.key)


def upsert_rows(rows: Sequence[Model]) -> list[dict[str, object]]:
    data = [row.asrow() for row in rows]
    if not data:
        raise ValueError("An upsert requires at least one row.")
    if any(left.keys() != right.keys() for left, right in pairwise(data)):
        raise ValueError("Upsert rows must set the same fields.")
    return data
