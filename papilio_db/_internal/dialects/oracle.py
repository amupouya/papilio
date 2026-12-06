from re import IGNORECASE, compile

from ...tools.exceptions import (
    AuthenticationExc,
    CheckExc,
    ConflictExc,
    ConnectionExc,
    DatabaseExc,
    DataExc,
    DeadlockExc,
    ForeignKeyExc,
    InterruptedExc,
    LockExc,
    LockTimeoutExc,
    MissingObjectExc,
    NotNullExc,
    PermissionExc,
    QueryTimeoutExc,
    ReadOnlyExc,
    ResourceExc,
    SerializationExc,
    StatementExc,
    TransactionExc,
    UnsupportedOperationExc,
)
from .._diagnostics import Location, as_int, as_sqlstate, as_str, state_type

_NAME = r'(?:[\w$#]+|"[\w$#]+")'
_CONSTRAINT = compile(
    rf"ORA-\d{{5}}: (?:unique constraint|check constraint|integrity constraint) "
    rf"\(({_NAME})\.({_NAME})\) violated(?:\b|\s|$)",
    IGNORECASE,
)
_TABLE_COLUMNS = compile(
    rf" on table ({_NAME})\.({_NAME}) "
    rf"columns \(({_NAME}(?:,\s*{_NAME})*)\)",
    IGNORECASE,
)
_NOT_NULL = compile(
    rf"ORA-01400: cannot insert NULL into \(({_NAME})\.({_NAME})\.({_NAME})\)",
    IGNORECASE,
)
_FULL_CODE = compile(r"(?:ORA|DPI|DPY)-\d+")

_CODES: dict[int, type[DatabaseExc]] = {
    1: ConflictExc,
    54: LockExc,
    60: DeadlockExc,
    900: StatementExc,
    904: MissingObjectExc,
    923: StatementExc,
    933: StatementExc,
    936: StatementExc,
    942: MissingObjectExc,
    1000: ResourceExc,
    1013: InterruptedExc,
    1017: AuthenticationExc,
    1031: PermissionExc,
    1033: ConnectionExc,
    1034: ConnectionExc,
    1045: PermissionExc,
    1089: ConnectionExc,
    1090: ConnectionExc,
    1400: NotNullExc,
    1407: NotNullExc,
    1426: DataExc,
    1438: DataExc,
    1461: DataExc,
    1652: ResourceExc,
    1653: ResourceExc,
    1722: DataExc,
    1858: DataExc,
    1861: DataExc,
    2290: CheckExc,
    2291: ForeignKeyExc,
    2292: ForeignKeyExc,
    3050: StatementExc,
    3113: ConnectionExc,
    3114: ConnectionExc,
    3135: ConnectionExc,
    4020: DeadlockExc,
    4043: MissingObjectExc,
    6502: DataExc,
    8177: SerializationExc,
    12154: ConnectionExc,
    12170: ConnectionExc,
    12514: ConnectionExc,
    12541: ConnectionExc,
    12545: ConnectionExc,
    12899: DataExc,
    14552: TransactionExc,
    16000: ReadOnlyExc,
    25408: ConnectionExc,
    30006: LockTimeoutExc,
}
_DRIVER_CODES: dict[str, type[DatabaseExc]] = {
    "DPI-1010": ConnectionExc,
    "DPI-1067": QueryTimeoutExc,
    "DPY-1001": ConnectionExc,
    "DPY-3010": UnsupportedOperationExc,
    "DPY-4011": ConnectionExc,
    "DPY-4024": QueryTimeoutExc,
    "DPY-6005": ConnectionExc,
}


def decode(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    source: object = error.args[0] if error.args else None
    code = as_int(getattr(source, "code", None))
    full_code = as_str(getattr(source, "full_code", None))
    if full_code and not _FULL_CODE.fullmatch(full_code):
        full_code = None
    message = as_str(getattr(source, "message", None))
    return _decode(fallback, code, full_code, message)


def decode_odbc(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    state = as_sqlstate(error.args[0]) if error.args else None
    message = as_str(error.args[1]) if len(error.args) > 1 else None
    match = _FULL_CODE.search(message) if message else None
    if match is None or message is None:
        return _decode(fallback, None, None, message, state)
    full_code = match[0]
    code = int(full_code[4:]) if full_code.startswith("ORA-") else None
    return _decode(fallback, code, full_code, message[match.start() :], state)


def _decode(
    fallback: type[DatabaseExc],
    code: int | None,
    full_code: str | None,
    message: str | None,
    state: str | None = None,
) -> DatabaseExc:
    category = _DRIVER_CODES.get(full_code) if full_code else None
    if (
        category is None
        and code
        and (full_code is None or full_code.startswith("ORA-"))
    ):
        category = _CODES.get(code)
    exc = category or state_type(state, fallback)
    location: Location = {}
    if message:
        if exc in (ConflictExc, ForeignKeyExc, CheckExc):
            match = _CONSTRAINT.match(message)
            if match:
                location["schema"] = match[1].strip('"')
                location["constraint"] = match[2].strip('"')
                detail = _TABLE_COLUMNS.match(message, match.end())
                if detail:
                    location = {
                        "schema": detail[1].strip('"'),
                        "table": detail[2].strip('"'),
                        "constraint": match[2].strip('"'),
                        "columns": tuple(
                            column.strip().strip('"') for column in detail[3].split(",")
                        ),
                    }
        elif exc is NotNullExc:
            match = _NOT_NULL.match(message)
            if match:
                location = {
                    "schema": match[1].strip('"'),
                    "table": match[2].strip('"'),
                    "columns": (match[3].strip('"'),),
                }
    return exc(
        dialect="oracle", native_code=full_code or code, sqlstate=state, **location
    )
