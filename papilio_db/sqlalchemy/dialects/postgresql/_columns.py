from enum import Enum as PythonEnum

from ...orm._column_type import ColumnType
from ...orm.col import Columns, JSONValue
from ._native import native
from .ext.permuteseq import PermutedInt


class PostgreSQLColumns(Columns):
    PermutedInt = staticmethod(PermutedInt)
    ARRAY = ColumnType(
        native.ARRAY, "as_tuple", "dimensions", "item_type", "zero_indexes"
    )
    BIT = ColumnType(native.BIT, "length", "varying")
    BYTEA = ColumnType(native.BYTEA, "length")
    CIDR = ColumnType(native.CIDR)
    CITEXT = ColumnType(native.CITEXT, "collation", "length")
    DATEMULTIRANGE = ColumnType(native.DATEMULTIRANGE)
    DATERANGE = ColumnType(native.DATERANGE)
    DOMAIN = ColumnType[object](
        native.DOMAIN,
        "check",
        "collation",
        "constraint_name",
        "create_type",
        "data_type",
        "inherit_schema",
        "metadata",
        "name",
        "not_null",
        "quote",
        "schema",
    )
    ENUM = ColumnType[str | PythonEnum](
        native.ENUM,
        "collation",
        "create_constraint",
        "create_type",
        "inherit_schema",
        "length",
        "metadata",
        "name",
        "native_enum",
        "omit_aliases",
        "quote",
        "schema",
        "sort_key_function",
        "validate_strings",
        "values_callable",
    )
    HSTORE = ColumnType[dict[str, str | None]](native.HSTORE, "text_type")
    INET = ColumnType(native.INET)
    INT4MULTIRANGE = ColumnType(native.INT4MULTIRANGE)
    INT4RANGE = ColumnType(native.INT4RANGE)
    INT8MULTIRANGE = ColumnType(native.INT8MULTIRANGE)
    INT8RANGE = ColumnType(native.INT8RANGE)
    INTERVAL = ColumnType(native.INTERVAL, "fields", "precision")
    JSON = ColumnType[JSONValue](native.JSON, "astext_type", "none_as_null")
    JSONB = ColumnType[JSONValue](native.JSONB, "astext_type", "none_as_null")
    JSONPATH = ColumnType(native.JSONPATH)
    MACADDR = ColumnType(native.MACADDR)
    MACADDR8 = ColumnType(native.MACADDR8)
    MONEY = ColumnType(native.MONEY)
    NUMMULTIRANGE = ColumnType(native.NUMMULTIRANGE)
    NUMRANGE = ColumnType(native.NUMRANGE)
    OID = ColumnType(native.OID)
    REGCLASS = ColumnType(native.REGCLASS)
    REGCONFIG = ColumnType(native.REGCONFIG)
    TIME = ColumnType(native.TIME, "precision", "timezone")
    TIMESTAMP = ColumnType(native.TIMESTAMP, "precision", "timezone")
    TSMULTIRANGE = ColumnType(native.TSMULTIRANGE)
    TSQUERY = ColumnType(native.TSQUERY)
    TSRANGE = ColumnType(native.TSRANGE)
    TSTZMULTIRANGE = ColumnType(native.TSTZMULTIRANGE)
    TSTZRANGE = ColumnType(native.TSTZRANGE)
    TSVECTOR = ColumnType(native.TSVECTOR)


col = PostgreSQLColumns()
