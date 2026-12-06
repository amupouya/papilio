from re import compile

from ...tools.exceptions import (
    CheckExc,
    ConflictExc,
    DatabaseExc,
    DataExc,
    ForeignKeyExc,
    IntegrityExc,
    InterruptedExc,
    LockExc,
    LockTimeoutExc,
    MissingObjectExc,
    NotNullExc,
    PermissionExc,
    ReadOnlyExc,
    ResourceExc,
    StatementExc,
)
from .._diagnostics import Location, as_int, as_str

_COLUMN = r"\w+\.\w+"
_COLUMNS = compile(
    rf"(?:UNIQUE|NOT NULL) constraint failed: ({_COLUMN}(?:, {_COLUMN})*)"
)
_MISSING = compile(r"(?:no such (?:table|view|column|function): [\w.]+)")

_EXTENDED: dict[int, type[DatabaseExc]] = {
    275: CheckExc,
    787: ForeignKeyExc,
    1299: NotNullExc,
    1555: ConflictExc,
    2067: ConflictExc,
    2579: ConflictExc,
    3091: DataExc,
    773: LockTimeoutExc,
}
_PRIMARY: dict[int, type[DatabaseExc]] = {
    1: StatementExc,
    3: PermissionExc,
    5: LockExc,
    6: LockExc,
    7: ResourceExc,
    8: ReadOnlyExc,
    9: InterruptedExc,
    13: ResourceExc,
    18: DataExc,
    19: IntegrityExc,
    20: DataExc,
    23: PermissionExc,
    25: StatementExc,
}


def decode(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    code = as_int(getattr(error, "sqlite_errorcode", None))
    message = as_str(error.args[0]) if error.args else None
    exc = fallback
    location: Location = {}
    if code is not None:
        exc = _EXTENDED.get(code) or _PRIMARY.get(code & 0xFF, fallback)
    if message and exc in (ConflictExc, NotNullExc):
        match = _COLUMNS.fullmatch(message)
        if match:
            fields = match[1].split(", ")
            table = fields[0].split(".")[0]
            if all(field.startswith(f"{table}.") for field in fields):
                location = {
                    "table": table,
                    "columns": tuple(field.split(".")[1] for field in fields),
                }
    elif message and code == 1 and _MISSING.fullmatch(message):
        exc = MissingObjectExc
    return exc(dialect="sqlite", native_code=code, **location)
