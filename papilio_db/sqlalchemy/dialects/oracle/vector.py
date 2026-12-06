from typing import Any, cast

from ...orm import types
from ._columns import col
from ._native import ColumnElement, SQLColumnExpression, func, literal_column, native

Vector = col.Vector
Metric = native.VectorDistanceType


def distance(
    left: SQLColumnExpression[Any],
    right: SQLColumnExpression[Any] | str,
    metric: Metric | None = None,
) -> ColumnElement[float | None]:
    """Build Oracle's VECTOR_DISTANCE expression."""
    metric_args = ()
    if metric is not None:
        token = literal_column(Metric(metric).value, type_=types.String())
        metric_args = (token,)
    expression = func.vector_distance(left, right, *metric_args, type_=types.Float())
    return cast(ColumnElement[float | None], expression)
