from enum import Enum as PythonEnum

from ...orm._column_type import ColumnType
from ...orm.col import Columns, JSONValue
from ._native import native
from .ext.permuteseq import PermutedInt


class PostgreSQLColumns(Columns):
    PermutedInt = staticmethod(PermutedInt)
    Array = ColumnType(
        native.ARRAY, "as_tuple", "dimensions", "item_type", "zero_indexes"
    )
    Bit = ColumnType(native.BIT, "length", "varying")
    Bytea = ColumnType(native.BYTEA, "length")
    Cidr = ColumnType(native.CIDR)
    CiText = ColumnType(native.CITEXT, "collation", "length")
    DateMultiRange = ColumnType(native.DATEMULTIRANGE)
    DateRange = ColumnType(native.DATERANGE)
    Domain = ColumnType[object](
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
    SqlEnum = ColumnType[str | PythonEnum](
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
    HStore = ColumnType[dict[str, str | None]](native.HSTORE, "text_type")
    Inet = ColumnType(native.INET)
    Int4MultiRange = ColumnType(native.INT4MULTIRANGE)
    Int4Range = ColumnType(native.INT4RANGE)
    Int8MultiRange = ColumnType(native.INT8MULTIRANGE)
    Int8Range = ColumnType(native.INT8RANGE)
    SqlInterval = ColumnType(native.INTERVAL, "fields", "precision")
    Json = ColumnType[JSONValue](native.JSON, "astext_type", "none_as_null")
    Jsonb = ColumnType[JSONValue](native.JSONB, "astext_type", "none_as_null")
    JsonPath = ColumnType(native.JSONPATH)
    MacAddr = ColumnType(native.MACADDR)
    MacAddr8 = ColumnType(native.MACADDR8)
    Money = ColumnType(native.MONEY)
    NumMultiRange = ColumnType(native.NUMMULTIRANGE)
    NumRange = ColumnType(native.NUMRANGE)
    Oid = ColumnType(native.OID)
    RegClass = ColumnType(native.REGCLASS)
    RegConfig = ColumnType(native.REGCONFIG)
    SqlTime = ColumnType(native.TIME, "precision", "timezone")
    Timestamp = ColumnType(native.TIMESTAMP, "precision", "timezone")
    TsMultiRange = ColumnType(native.TSMULTIRANGE)
    TsQuery = ColumnType(native.TSQUERY)
    TsRange = ColumnType(native.TSRANGE)
    TsTzMultiRange = ColumnType(native.TSTZMULTIRANGE)
    TsTzRange = ColumnType(native.TSTZRANGE)
    TsVector = ColumnType(native.TSVECTOR)


col = PostgreSQLColumns()
