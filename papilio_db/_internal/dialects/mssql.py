from re import compile

from ...tools.exceptions import (
    AuthenticationExc,
    CheckExc,
    ConflictExc,
    DatabaseExc,
    DataExc,
    DeadlockExc,
    ForeignKeyExc,
    IntegrityExc,
    InterruptedExc,
    LockTimeoutExc,
    MissingObjectExc,
    NotNullExc,
    PermissionExc,
    ResourceExc,
    SerializationExc,
    StatementExc,
    TransactionExc,
)
from .._diagnostics import Location, as_sqlstate, as_str, state_type

_ODBC_NUMBER = compile(r"\((-?\d{1,10})\) \(SQL\w+\)\s*\Z")
_NAME = r"[\w$#@]+"
_DUPLICATE = compile(
    rf"(?:Violation of (?:PRIMARY|UNIQUE) KEY constraint '({_NAME})'\. "
    rf"Cannot insert duplicate key in object '(?:(?P<schema>{_NAME})\.)?"
    rf"(?P<table>{_NAME})'\.|"
    rf"Cannot insert duplicate key row in object '(?:(?P<index_schema>{_NAME})\.)?"
    rf"(?P<index_table>{_NAME})' with unique index '(?P<index>{_NAME})'\.)"
)
_CONSTRAINT = compile(
    rf"The \w+ statement conflicted with the (FOREIGN KEY|REFERENCE|CHECK) "
    rf'constraint "({_NAME})"\.'
)
_NOT_NULL = compile(rf"Cannot insert the value NULL into column '({_NAME})',")

_CODES: dict[int, type[DatabaseExc]] = {
    102: StatementExc,
    156: StatementExc,
    207: MissingObjectExc,
    208: MissingObjectExc,
    229: PermissionExc,
    230: PermissionExc,
    245: DataExc,
    262: PermissionExc,
    515: NotNullExc,
    547: IntegrityExc,
    911: MissingObjectExc,
    916: PermissionExc,
    1205: DeadlockExc,
    1222: LockTimeoutExc,
    2601: ConflictExc,
    2627: ConflictExc,
    2628: DataExc,
    2812: MissingObjectExc,
    3701: MissingObjectExc,
    3902: TransactionExc,
    3930: TransactionExc,
    3960: SerializationExc,
    8114: DataExc,
    8115: DataExc,
    8152: DataExc,
    8645: ResourceExc,
    9002: ResourceExc,
    18456: AuthenticationExc,
}


def decode(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    args = error.args
    state = as_sqlstate(args[0]) if args else None
    message = as_str(args[1]) if len(args) > 1 else None
    number = _ODBC_NUMBER.search(message) if message else None
    code = int(number[1]) if number else None
    category = _CODES.get(code) if code is not None else None
    exc = category or (
        InterruptedExc if state == "HY008" else state_type(state, fallback)
    )
    location: Location = {}
    if message:
        # PyODBC prefixes the server text with the ODBC diagnostic origin.
        detail = message.partition("[SQL Server]")[2]
        if exc is ConflictExc:
            match = _DUPLICATE.match(detail)
            if match:
                location = {
                    "constraint": match["index"] or match[1],
                    "schema": match["schema"] or match["index_schema"],
                    "table": match["table"] or match["index_table"],
                }
        elif code == 547:
            match = _CONSTRAINT.match(detail)
            if match:
                exc = CheckExc if match[1] == "CHECK" else ForeignKeyExc
                location["constraint"] = match[2]
        elif exc is NotNullExc:
            match = _NOT_NULL.match(detail)
            if match:
                location["columns"] = (match[1],)
    return exc(dialect="mssql", native_code=code, sqlstate=state, **location)
