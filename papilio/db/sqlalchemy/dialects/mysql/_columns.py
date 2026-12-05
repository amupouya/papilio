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
    BIGINT = ColumnType(native.BIGINT, *_INTEGER_OPTIONS)
    BIT = ColumnType[int](native.BIT, "length")
    CHAR = ColumnType(native.CHAR, *_STRING_OPTIONS)
    DATETIME = ColumnType(native.DATETIME, "fsp", "timezone")
    DECIMAL = ColumnType[NumericValue](native.DECIMAL, *_MYSQL_NUMERIC_OPTIONS)
    DOUBLE = ColumnType[NumericValue](native.DOUBLE, *_MYSQL_NUMERIC_OPTIONS)
    ENUM = ColumnType(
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
    FLOAT = ColumnType[NumericValue](native.FLOAT, *_MYSQL_NUMERIC_OPTIONS)
    INET4 = ColumnType(native.INET4)
    INET6 = ColumnType(native.INET6)
    INTEGER = ColumnType(native.INTEGER, *_INTEGER_OPTIONS)
    JSON = ColumnType[JSONValue](native.JSON, "none_as_null")
    LONGBLOB = ColumnType(native.LONGBLOB, "length")
    LONGTEXT = ColumnType(native.LONGTEXT, *_STRING_OPTIONS)
    MEDIUMBLOB = ColumnType(native.MEDIUMBLOB, "length")
    MEDIUMINT = ColumnType(native.MEDIUMINT, *_INTEGER_OPTIONS)
    MEDIUMTEXT = ColumnType(native.MEDIUMTEXT, *_STRING_OPTIONS)
    NCHAR = ColumnType(native.NCHAR, *_STRING_OPTIONS)
    NUMERIC = ColumnType[NumericValue](native.NUMERIC, *_MYSQL_NUMERIC_OPTIONS)
    NVARCHAR = ColumnType(native.NVARCHAR, *_STRING_OPTIONS)
    REAL = ColumnType[NumericValue](native.REAL, *_MYSQL_NUMERIC_OPTIONS)
    SET = cast(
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
    SMALLINT = ColumnType(native.SMALLINT, *_INTEGER_OPTIONS)
    TEXT = ColumnType(native.TEXT, *_STRING_OPTIONS)
    TIME = ColumnType(native.TIME, "fsp", "timezone")
    TIMESTAMP = ColumnType(native.TIMESTAMP, "fsp", "timezone")
    TINYBLOB = ColumnType(native.TINYBLOB, "length")
    TINYINT = ColumnType(native.TINYINT, *_INTEGER_OPTIONS)
    TINYTEXT = ColumnType(native.TINYTEXT, *_STRING_OPTIONS)
    VARCHAR = ColumnType(native.VARCHAR, *_STRING_OPTIONS)
    YEAR = ColumnType(native.YEAR, "display_width")


col = MySQLColumns()
