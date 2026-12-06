from decimal import Decimal
from typing import cast

from ...orm._column_type import ColumnType
from ...orm.col import FLOAT_OPTIONS, Columns, JSONValue, NumericValue, UUIDValue
from ._native import native


class SQLServerColumns(Columns):
    Bit = ColumnType(native.BIT, "create_constraint", "name")
    DateTime2 = ColumnType(native.DATETIME2, "precision", "timezone")
    DateTimeOffset = ColumnType(native.DATETIMEOFFSET, "precision", "timezone")
    DoublePrecision = ColumnType[NumericValue](native.DOUBLE_PRECISION, *FLOAT_OPTIONS)
    Image = ColumnType(native.IMAGE, "length")
    Json = ColumnType[JSONValue](native.JSON, "none_as_null")
    Money = ColumnType[Decimal](native.MONEY)
    NText = ColumnType(native.NTEXT, "collation", "length")
    Real = ColumnType[NumericValue](native.REAL, *FLOAT_OPTIONS)
    RowVersion = ColumnType(native.ROWVERSION, "convert_int")
    SmallDateTime = ColumnType(native.SMALLDATETIME, "timezone")
    SmallMoney = ColumnType[Decimal](native.SMALLMONEY)
    SqlVariant = ColumnType[object](native.SQL_VARIANT)
    SqlTime = ColumnType(native.TIME, "precision", "timezone")
    Timestamp = ColumnType(native.TIMESTAMP, "convert_int")
    TinyInt = ColumnType(native.TINYINT)
    UniqueIdentifier = cast(
        ColumnType[UUIDValue],
        ColumnType(native.UNIQUEIDENTIFIER, "as_uuid"),
    )
    VarBinary = ColumnType(native.VARBINARY, "filestream", "length")
    Xml = ColumnType(native.XML, "collation", "length")


col = SQLServerColumns()
