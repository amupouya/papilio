from ...orm._column_type import ColumnType
from ...orm.col import Columns, JSONValue
from ._native import native


class SQLiteColumns(Columns):
    DATE = ColumnType(native.DATE, "regexp", "storage_format")
    DATETIME = ColumnType(native.DATETIME, "regexp", "storage_format", "timezone")
    JSON = ColumnType[JSONValue](native.JSON, "none_as_null")
    TIME = ColumnType(native.TIME, "regexp", "storage_format", "timezone")


col = SQLiteColumns()
