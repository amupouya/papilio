from datetime import datetime
from decimal import Decimal as PythonDecimal
from enum import Enum as PythonEnum
from typing import Literal, Unpack, cast, overload
from uuid import UUID as PythonUUID

from ._column_type import ColumnType
from ._native import Mapped, SchemaEventTarget, mapped_column, schema, types
from ._options import ColumnOptions

type NumericValue = PythonDecimal | float

NUMERIC_OPTIONS = ("asdecimal", "decimal_return_scale", "precision", "scale")
type UUIDValue = PythonUUID | str
type JSONValue = (
    None | bool | int | float | str | list[JSONValue] | dict[str, JSONValue]
)


class Columns:
    """The common column declarations available in every dialect."""

    FK = schema.ForeignKey

    @overload
    @staticmethod
    def Field[T](
        data_type: types.TypeEngine[T] | type[types.TypeEngine[T]],
        /,
        *constraints: SchemaEventTarget,
        nullable: Literal[False] = False,
        **options: Unpack[ColumnOptions[T]],
    ) -> Mapped[T]: ...

    @overload
    @staticmethod
    def Field[T](
        data_type: types.TypeEngine[T] | type[types.TypeEngine[T]],
        /,
        *constraints: SchemaEventTarget,
        nullable: bool,
        **options: Unpack[ColumnOptions[T | None]],
    ) -> Mapped[T | None]: ...

    @staticmethod
    def Field[T](
        data_type: types.TypeEngine[T] | type[types.TypeEngine[T]],
        /,
        *constraints: SchemaEventTarget,
        nullable: bool = False,
        **options: Unpack[ColumnOptions[T | None]],
    ) -> Mapped[T | None]:
        """Declare a column using a native SQLAlchemy type."""
        column = mapped_column(data_type, *constraints, nullable=nullable, **options)
        return cast(Mapped[T | None], column)

    @overload
    @staticmethod
    def Bool(
        *constraints: SchemaEventTarget,
        nullable: Literal[False] = False,
        create_constraint: bool = False,
        constraint_name: str | None = None,
        **options: Unpack[ColumnOptions[bool]],
    ) -> Mapped[bool]: ...

    @overload
    @staticmethod
    def Bool(
        *constraints: SchemaEventTarget,
        nullable: bool,
        create_constraint: bool = False,
        constraint_name: str | None = None,
        **options: Unpack[ColumnOptions[bool | None]],
    ) -> Mapped[bool | None]: ...

    @staticmethod
    def Bool(
        *constraints: SchemaEventTarget,
        nullable: bool = False,
        create_constraint: bool = False,
        constraint_name: str | None = None,
        **options: Unpack[ColumnOptions[bool | None]],
    ) -> Mapped[bool | None]:
        data_type = types.Boolean(
            create_constraint=create_constraint, name=constraint_name
        )
        return Columns.Field(data_type, *constraints, nullable=nullable, **options)

    @overload
    @staticmethod
    def Char(
        length: int | None = None,
        *constraints: SchemaEventTarget,
        collation: str | None = None,
        nullable: Literal[False] = False,
        **options: Unpack[ColumnOptions[str]],
    ) -> Mapped[str]: ...

    @overload
    @staticmethod
    def Char(
        length: int | None = None,
        *constraints: SchemaEventTarget,
        collation: str | None = None,
        nullable: bool,
        **options: Unpack[ColumnOptions[str | None]],
    ) -> Mapped[str | None]: ...

    @staticmethod
    def Char(
        length: int | None = None,
        *constraints: SchemaEventTarget,
        collation: str | None = None,
        nullable: bool = False,
        **options: Unpack[ColumnOptions[str | None]],
    ) -> Mapped[str | None]:
        data_type = types.String(length=length, collation=collation)
        return Columns.Field(data_type, *constraints, nullable=nullable, **options)

    @overload
    @staticmethod
    def DateTime(
        *constraints: SchemaEventTarget,
        timezone: bool = False,
        nullable: Literal[False] = False,
        **options: Unpack[ColumnOptions[datetime]],
    ) -> Mapped[datetime]: ...

    @overload
    @staticmethod
    def DateTime(
        *constraints: SchemaEventTarget,
        timezone: bool = False,
        nullable: bool,
        **options: Unpack[ColumnOptions[datetime | None]],
    ) -> Mapped[datetime | None]: ...

    @staticmethod
    def DateTime(
        *constraints: SchemaEventTarget,
        timezone: bool = False,
        nullable: bool = False,
        **options: Unpack[ColumnOptions[datetime | None]],
    ) -> Mapped[datetime | None]:
        data_type = types.DateTime(timezone=timezone)
        return Columns.Field(data_type, *constraints, nullable=nullable, **options)

    @overload
    @staticmethod
    def Int(
        *constraints: SchemaEventTarget,
        nullable: Literal[False] = False,
        **options: Unpack[ColumnOptions[int]],
    ) -> Mapped[int]: ...

    @overload
    @staticmethod
    def Int(
        *constraints: SchemaEventTarget,
        nullable: bool,
        **options: Unpack[ColumnOptions[int | None]],
    ) -> Mapped[int | None]: ...

    @staticmethod
    def Int(
        *constraints: SchemaEventTarget,
        nullable: bool = False,
        **options: Unpack[ColumnOptions[int | None]],
    ) -> Mapped[int | None]:
        return Columns.Field(types.Integer, *constraints, nullable=nullable, **options)

    @overload
    @staticmethod
    def Text(
        *constraints: SchemaEventTarget,
        collation: str | None = None,
        nullable: Literal[False] = False,
        **options: Unpack[ColumnOptions[str]],
    ) -> Mapped[str]: ...

    @overload
    @staticmethod
    def Text(
        *constraints: SchemaEventTarget,
        collation: str | None = None,
        nullable: bool,
        **options: Unpack[ColumnOptions[str | None]],
    ) -> Mapped[str | None]: ...

    @staticmethod
    def Text(
        *constraints: SchemaEventTarget,
        collation: str | None = None,
        nullable: bool = False,
        **options: Unpack[ColumnOptions[str | None]],
    ) -> Mapped[str | None]:
        data_type = types.Text(collation=collation)
        return Columns.Field(data_type, *constraints, nullable=nullable, **options)

    ARRAY = ColumnType(
        types.ARRAY[object], "as_tuple", "dimensions", "item_type", "zero_indexes"
    )
    BIGINT = ColumnType(types.BIGINT)
    BINARY = ColumnType(types.BINARY, "length")
    BLOB = ColumnType(types.BLOB, "length")
    BOOLEAN = ColumnType(types.BOOLEAN, "create_constraint", "name")
    BigInteger = ColumnType(types.BigInteger)
    Boolean = ColumnType(types.Boolean, "create_constraint", "name")
    CHAR = ColumnType(types.CHAR, "collation", "length")
    CLOB = ColumnType(types.CLOB, "collation", "length")
    DATE = ColumnType(types.DATE)
    DATETIME = ColumnType(types.DATETIME, "timezone")
    DECIMAL = ColumnType(types.DECIMAL[NumericValue], *NUMERIC_OPTIONS)
    DOUBLE = ColumnType(types.DOUBLE[NumericValue], *NUMERIC_OPTIONS)
    DOUBLE_PRECISION = ColumnType(
        types.DOUBLE_PRECISION[NumericValue], *NUMERIC_OPTIONS
    )
    Date = ColumnType(types.Date)
    Double = ColumnType(types.Double[NumericValue], *NUMERIC_OPTIONS)
    Enum = cast(
        ColumnType[str | PythonEnum],
        ColumnType(
            types.Enum,
            "collation",
            "create_constraint",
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
        ),
    )
    FLOAT = ColumnType(types.FLOAT[NumericValue], *NUMERIC_OPTIONS)
    Float = ColumnType(types.Float[NumericValue], *NUMERIC_OPTIONS)
    INT = ColumnType(types.INT)
    INTEGER = ColumnType(types.INTEGER)
    Integer = ColumnType(types.Integer)
    Interval = ColumnType(types.Interval, "day_precision", "native", "second_precision")
    JSON = ColumnType[JSONValue](types.JSON, "none_as_null")
    LargeBinary = ColumnType(types.LargeBinary, "length")
    MatchType = ColumnType(types.MatchType, "create_constraint", "name")
    NCHAR = ColumnType(types.NCHAR, "collation", "length")
    NUMERIC = ColumnType(types.NUMERIC[NumericValue], *NUMERIC_OPTIONS)
    NVARCHAR = ColumnType(types.NVARCHAR, "collation", "length")
    NullType = ColumnType(types.NullType)
    Numeric = ColumnType(types.Numeric[NumericValue], *NUMERIC_OPTIONS)
    PickleType = ColumnType[object](
        types.PickleType, "comparator", "impl", "pickler", "protocol"
    )
    REAL = ColumnType(types.REAL[NumericValue], *NUMERIC_OPTIONS)
    SMALLINT = ColumnType(types.SMALLINT)
    SmallInteger = ColumnType(types.SmallInteger)
    String = ColumnType(types.String, "collation", "length")
    TEXT = ColumnType(types.TEXT, "collation", "length")
    TIME = ColumnType(types.TIME, "timezone")
    TIMESTAMP = ColumnType(types.TIMESTAMP, "timezone")
    Time = ColumnType(types.Time, "timezone")
    TupleType = ColumnType(types.TupleType)
    UUID = cast(ColumnType[UUIDValue], ColumnType(types.UUID, "as_uuid", "native_uuid"))
    Unicode = ColumnType(types.Unicode, "collation", "length")
    UnicodeText = ColumnType(types.UnicodeText, "collation", "length")
    Uuid = cast(ColumnType[UUIDValue], ColumnType(types.Uuid, "as_uuid", "native_uuid"))
    VARBINARY = ColumnType(types.VARBINARY, "length")
    VARCHAR = ColumnType(types.VARCHAR, "collation", "length")

    BigInt = BigInteger
    Binary = LargeBinary
    Bytes = LargeBinary
    Decimal = Numeric
    SmallInt = SmallInteger


col = Columns()
