from typing import cast

from ...orm import types
from ...orm._column_type import ColumnType
from ._native import RasterElement, WKBElement, native

_GEOMETRY_OPTIONS = (
    "geometry_type",
    "srid",
    "dimension",
    "spatial_index",
    "use_N_D_index",
    "use_typmod",
    "from_text",
)

Geometry = ColumnType(
    cast(type[types.TypeEngine[WKBElement]], native.Geometry), *_GEOMETRY_OPTIONS
)
Geography = ColumnType(
    cast(type[types.TypeEngine[WKBElement]], native.Geography), *_GEOMETRY_OPTIONS
)
Raster = ColumnType(
    cast(type[types.TypeEngine[RasterElement]], native.Raster),
    "spatial_index",
    "from_text",
)
