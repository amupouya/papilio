from re import Pattern, compile
from typing import Literal

from ...tools.exceptions import (
    AuthenticationExc,
    CheckExc,
    ConflictExc,
    ConnectionExc,
    DatabaseExc,
    DataExc,
    DeadlockExc,
    ForeignKeyExc,
    IntegrityExc,
    InterruptedExc,
    LockExc,
    LockTimeoutExc,
    MissingObjectExc,
    NotNullExc,
    PermissionExc,
    QueryTimeoutExc,
    ReadOnlyExc,
    ResourceExc,
    StatementExc,
    UnsupportedOperationExc,
)
from .._diagnostics import Location, as_int, as_sqlstate, as_str, state_type

_DUPLICATE = compile(r"Duplicate entry '[\s\S]*' for key '([\w$]+)(?:\.([\w$]+))?'")
_NOT_NULL = compile(r"Column '([\w$]+)' cannot be null")
_CHECK = compile(r"Check constraint '([\w$]+)' is violated\.")
_FOREIGN_KEY = compile(
    r"Cannot (?:add or update a child|delete or update a parent) row: "
    r"a foreign key constraint fails \(`([\w$]+)`\.`([\w$]+)`, "
    r"CONSTRAINT `([\w$]+)` FOREIGN KEY \((`[\w$]+`(?:,\s*`[\w$]+`)*)\) "
    r"REFERENCES [\s\S]+\)"
)

_CODES: dict[int, type[DatabaseExc]] = {
    1021: ResourceExc,
    1037: ResourceExc,
    1038: ResourceExc,
    1040: ResourceExc,
    1044: PermissionExc,
    1045: AuthenticationExc,
    1048: NotNullExc,
    1049: MissingObjectExc,
    1051: MissingObjectExc,
    1054: MissingObjectExc,
    1062: ConflictExc,
    1064: StatementExc,
    1114: ResourceExc,
    1142: PermissionExc,
    1143: PermissionExc,
    1146: MissingObjectExc,
    1205: LockTimeoutExc,
    1213: DeadlockExc,
    1216: ForeignKeyExc,
    1217: ForeignKeyExc,
    1227: PermissionExc,
    1235: UnsupportedOperationExc,
    1264: DataExc,
    1290: StatementExc,
    1292: DataExc,
    1305: MissingObjectExc,
    1317: InterruptedExc,
    1364: IntegrityExc,
    1366: DataExc,
    1406: DataExc,
    1412: StatementExc,
    1451: ForeignKeyExc,
    1452: ForeignKeyExc,
    1792: ReadOnlyExc,
    2002: ConnectionExc,
    2003: ConnectionExc,
    2005: ConnectionExc,
    2006: ConnectionExc,
    2013: ConnectionExc,
    2055: ConnectionExc,
}
_MYSQL_CODES: dict[int, type[DatabaseExc]] = {
    3024: QueryTimeoutExc,
    3572: LockExc,
    3819: CheckExc,
}


def decode(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    return decode_mysql(error, fallback, "mysql", _MYSQL_CODES, _CHECK)


def decode_mysql(
    error: BaseException,
    fallback: type[DatabaseExc],
    dialect: Literal["mysql", "mariadb"],
    specific_codes: dict[int, type[DatabaseExc]],
    check_pattern: Pattern[str],
) -> DatabaseExc:
    args = error.args
    code = as_int(getattr(error, "errno", None)) or (as_int(args[0]) if args else None)
    state = as_sqlstate(getattr(error, "sqlstate", None))
    message = as_str(getattr(error, "msg", None)) or (
        as_str(args[1]) if len(args) > 1 else None
    )
    category = (specific_codes.get(code) or _CODES.get(code)) if code else None
    exc = category or state_type(state, fallback)
    location: Location = {}
    if message:
        if exc is ConflictExc:
            match = _DUPLICATE.fullmatch(message)
            if match:
                location = {
                    "table": match[1] if match[2] else None,
                    "constraint": match[2] or match[1],
                }
        elif exc is NotNullExc:
            match = _NOT_NULL.fullmatch(message)
            if match:
                location["columns"] = (match[1],)
        elif exc is CheckExc:
            match = check_pattern.fullmatch(message)
            if match:
                location["constraint"] = match[1]
                if match.lastindex == 3:
                    location["schema"] = match[2]
                    location["table"] = match[3]
        elif code == 1452:
            match = _FOREIGN_KEY.fullmatch(message)
            if match:
                location = {
                    "schema": match[1],
                    "table": match[2],
                    "constraint": match[3],
                    "columns": tuple(
                        column.strip().strip("`") for column in match[4].split(",")
                    ),
                }
    return exc(dialect=dialect, native_code=code, sqlstate=state, **location)
