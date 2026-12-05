from typing import cast

from ....orm import types
from ....orm._column_type import ColumnType
from ._native import HalfVector, NDArray, SparseVector, float32, native

Vector = ColumnType(
    cast(type[types.TypeEngine[NDArray[float32]]], native.VECTOR), "dim"
)
HalfVec = ColumnType(cast(type[types.TypeEngine[HalfVector]], native.HALFVEC), "dim")
SparseVec = ColumnType(
    cast(type[types.TypeEngine[SparseVector]], native.SPARSEVEC), "dim"
)
Bit = ColumnType(cast(type[types.TypeEngine[object]], native.BIT), "length")
