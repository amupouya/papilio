from ...orm._column_type import ColumnType
from ...orm.col import FLOAT_OPTIONS, Columns, NumericValue
from ._native import native


class OracleColumns(Columns):
    BFile = ColumnType(native.BFILE, "length")
    BinaryDouble = ColumnType(native.BINARY_DOUBLE, *FLOAT_OPTIONS)
    BinaryFloat = ColumnType(native.BINARY_FLOAT, *FLOAT_OPTIONS)
    SqlDate = ColumnType(native.DATE, "timezone")
    SqlFloat = ColumnType[NumericValue](
        native.FLOAT,
        "asdecimal",
        "binary_precision",
        "decimal_return_scale",
    )
    SqlInterval = ColumnType(native.INTERVAL, "day_precision", "second_precision")
    Long = ColumnType(native.LONG, "collation", "length")
    NClob = ColumnType(native.NCLOB, "collation", "length")
    Number = ColumnType[int | NumericValue](
        native.NUMBER, "asdecimal", "precision", "scale"
    )
    NVarChar2 = ColumnType(native.NVARCHAR2, "collation", "length")
    Raw = ColumnType(native.RAW, "length")
    RowId = ColumnType[str](native.ROWID)
    Timestamp = ColumnType(native.TIMESTAMP, "local_timezone", "timezone")
    VarChar2 = ColumnType(native.VARCHAR2, "collation", "length")
    Vector = ColumnType[object](native.VECTOR, "dim", "storage_format", "storage_type")


col = OracleColumns()
