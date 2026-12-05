from ...orm._column_type import ColumnType
from ...orm.col import Columns, NumericValue
from ._native import native


class OracleColumns(Columns):
    BFILE = ColumnType(native.BFILE, "length")
    BINARY_DOUBLE = ColumnType(
        native.BINARY_DOUBLE, "asdecimal", "decimal_return_scale", "precision", "scale"
    )
    BINARY_FLOAT = ColumnType(
        native.BINARY_FLOAT, "asdecimal", "decimal_return_scale", "precision", "scale"
    )
    DATE = ColumnType(native.DATE, "timezone")
    FLOAT = ColumnType[NumericValue](
        native.FLOAT,
        "asdecimal",
        "binary_precision",
        "decimal_return_scale",
        "precision",
        "scale",
    )
    INTERVAL = ColumnType(native.INTERVAL, "day_precision", "second_precision")
    LONG = ColumnType(native.LONG, "collation", "length")
    NCLOB = ColumnType(native.NCLOB, "collation", "length")
    NUMBER = ColumnType[int | NumericValue](
        native.NUMBER, "asdecimal", "decimal_return_scale", "precision", "scale"
    )
    NVARCHAR2 = ColumnType(native.NVARCHAR2, "collation", "length")
    RAW = ColumnType(native.RAW, "length")
    ROWID = ColumnType[str](native.ROWID)
    TIMESTAMP = ColumnType(native.TIMESTAMP, "local_timezone", "timezone")
    VARCHAR2 = ColumnType(native.VARCHAR2, "collation", "length")
    VECTOR = ColumnType[object](native.VECTOR, "dim", "storage_format", "storage_type")


col = OracleColumns()
