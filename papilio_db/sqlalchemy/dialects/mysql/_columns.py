from typing import cast

from ...orm._column_type import ColumnType
from ...orm.col import NUMERIC_OPTIONS, Columns, JSONValue, NumericValue
from ._native import native

_INTEGER_OPTIONS = ("display_width", "unsigned", "zerofill")
_STRING_OPTIONS = (
    "ascii",
    "binary",
    "charset",
    "collation",
    "length",
    "national",
    "unicode",
)
_MYSQL_NUMERIC_OPTIONS = (*NUMERIC_OPTIONS, "unsigned", "zerofill")


class MySQLColumns(Columns):
    SqlBigInt = ColumnType(native.BIGINT, *_INTEGER_OPTIONS)
    Bit = ColumnType[int](native.BIT, "length")
    SqlChar = ColumnType(native.CHAR, *_STRING_OPTIONS)
    SqlDateTime = ColumnType(native.DATETIME, "fsp", "timezone")
    SqlDecimal = ColumnType[NumericValue](native.DECIMAL, *_MYSQL_NUMERIC_OPTIONS)
    SqlDouble = ColumnType[NumericValue](native.DOUBLE, *_MYSQL_NUMERIC_OPTIONS)
    SqlEnum = ColumnType(
        native.ENUM,
        "ascii",
        "binary",
        "charset",
        "collation",
        "create_constraint",
        "create_type",
        "inherit_schema",
        "length",
        "metadata",
        "name",
        "national",
        "native_enum",
        "omit_aliases",
        "quote",
        "schema",
        "sort_key_function",
        "unicode",
        "validate_strings",
        "values_callable",
    )
    SqlFloat = ColumnType[NumericValue](native.FLOAT, *_MYSQL_NUMERIC_OPTIONS)
    Inet4 = ColumnType(native.INET4)
    Inet6 = ColumnType(native.INET6)
    SqlInteger = ColumnType(native.INTEGER, *_INTEGER_OPTIONS)
    Json = ColumnType[JSONValue](native.JSON, "none_as_null")
    LongBlob = ColumnType(native.LONGBLOB, "length")
    LongText = ColumnType(native.LONGTEXT, *_STRING_OPTIONS)
    MediumBlob = ColumnType(native.MEDIUMBLOB, "length")
    MediumInt = ColumnType(native.MEDIUMINT, *_INTEGER_OPTIONS)
    MediumText = ColumnType(native.MEDIUMTEXT, *_STRING_OPTIONS)
    NChar = ColumnType(native.NCHAR, *_STRING_OPTIONS)
    SqlNumeric = ColumnType[NumericValue](native.NUMERIC, *_MYSQL_NUMERIC_OPTIONS)
    NVarChar = ColumnType(native.NVARCHAR, *_STRING_OPTIONS)
    Real = ColumnType[NumericValue](native.REAL, *_MYSQL_NUMERIC_OPTIONS)
    Set = cast(
        ColumnType[set[str]],
        ColumnType(
            native.SET,
            "ascii",
            "binary",
            "charset",
            "collation",
            "length",
            "national",
            "retrieve_as_bitwise",
            "unicode",
        ),
    )
    SqlSmallInt = ColumnType(native.SMALLINT, *_INTEGER_OPTIONS)
    SqlText = ColumnType(native.TEXT, *_STRING_OPTIONS)
    SqlTime = ColumnType(native.TIME, "fsp", "timezone")
    Timestamp = ColumnType(native.TIMESTAMP, "fsp", "timezone")
    TinyBlob = ColumnType(native.TINYBLOB, "length")
    TinyInt = ColumnType(native.TINYINT, *_INTEGER_OPTIONS)
    TinyText = ColumnType(native.TINYTEXT, *_STRING_OPTIONS)
    VarChar = ColumnType(native.VARCHAR, *_STRING_OPTIONS)
    Year = ColumnType(native.YEAR, "display_width")


col = MySQLColumns()
