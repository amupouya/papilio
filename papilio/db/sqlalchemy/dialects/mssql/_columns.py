from decimal import Decimal
from typing import cast

from ...orm._column_type import ColumnType
from ...orm.col import Columns, JSONValue, NumericValue, UUIDValue
from ._native import native


class SQLServerColumns(Columns):
    BIT = ColumnType(
        native.BIT,
        "create_constraint",
        "inherit_schema",
        "metadata",
        "name",
        "quote",
        "schema",
    )
    DATETIME2 = ColumnType(native.DATETIME2, "precision", "timezone")
    DATETIMEOFFSET = ColumnType(native.DATETIMEOFFSET, "precision", "timezone")
    DOUBLE_PRECISION = ColumnType[NumericValue](
        native.DOUBLE_PRECISION,
        "asdecimal",
        "decimal_return_scale",
        "precision",
        "scale",
    )
    IMAGE = ColumnType(native.IMAGE, "length")
    JSON = ColumnType[JSONValue](native.JSON, "none_as_null")
    MONEY = ColumnType[Decimal](native.MONEY)
    NTEXT = ColumnType(native.NTEXT, "collation", "length")
    REAL = ColumnType[NumericValue](
        native.REAL, "asdecimal", "decimal_return_scale", "precision", "scale"
    )
    ROWVERSION = ColumnType(native.ROWVERSION, "convert_int", "length")
    SMALLDATETIME = ColumnType(native.SMALLDATETIME, "timezone")
    SMALLMONEY = ColumnType[Decimal](native.SMALLMONEY)
    SQL_VARIANT = ColumnType[object](native.SQL_VARIANT)
    TIME = ColumnType(native.TIME, "precision", "timezone")
    TIMESTAMP = ColumnType(native.TIMESTAMP, "convert_int", "length")
    TINYINT = ColumnType(native.TINYINT)
    UNIQUEIDENTIFIER = cast(
        ColumnType[UUIDValue],
        ColumnType(native.UNIQUEIDENTIFIER, "as_uuid", "native_uuid"),
    )
    VARBINARY = ColumnType(native.VARBINARY, "filestream", "length")
    XML = ColumnType(native.XML, "collation", "length")


col = SQLServerColumns()
