from ...orm._column_type import ColumnType
from ...orm.col import Columns, JSONValue
from ._native import native


class SQLiteColumns(Columns):
    SqlDate = ColumnType(native.DATE, "regexp", "storage_format")
    SqlDateTime = ColumnType(native.DATETIME, "regexp", "storage_format", "timezone")
    Json = ColumnType[JSONValue](native.JSON, "none_as_null")
    SqlTime = ColumnType(native.TIME, "regexp", "storage_format", "timezone")


col = SQLiteColumns()
