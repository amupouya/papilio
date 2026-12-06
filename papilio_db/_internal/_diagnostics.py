from re import compile
from typing import TypedDict

from ..tools.exceptions import (
    AuthenticationExc,
    ConnectionExc,
    DatabaseExc,
    DataExc,
    DeadlockExc,
    IntegrityExc,
    MissingObjectExc,
    QueryTimeoutExc,
    ReadOnlyExc,
    ResourceExc,
    SerializationExc,
    StatementExc,
    TransactionExc,
    UnsupportedOperationExc,
)

_SQLSTATE = compile(r"[0-9A-Z]{5}")

_STATES: dict[str, type[DatabaseExc]] = {
    "25006": ReadOnlyExc,
    "40001": SerializationExc,
    "40P01": DeadlockExc,
    "42S02": MissingObjectExc,
    "42S22": MissingObjectExc,
    "HYC00": UnsupportedOperationExc,
    "HYT00": QueryTimeoutExc,
    "HYT01": ConnectionExc,
    "IM002": ConnectionExc,
    "IM003": ConnectionExc,
    "IM004": ConnectionExc,
}

_STATE_CLASSES: dict[str, type[DatabaseExc]] = {
    "07": StatementExc,
    "08": ConnectionExc,
    "0A": UnsupportedOperationExc,
    "21": StatementExc,
    "22": DataExc,
    "23": IntegrityExc,
    "24": StatementExc,
    "25": TransactionExc,
    "28": AuthenticationExc,
    "2D": TransactionExc,
    "3B": TransactionExc,
    "40": TransactionExc,
    "42": StatementExc,
    "53": ResourceExc,
}


class Location(TypedDict, total=False):
    schema: str | None
    table: str | None
    constraint: str | None
    columns: tuple[str, ...] | None


def as_str(value: object) -> str | None:
    return value if isinstance(value, str) and value else None


def as_int(value: object) -> int | None:
    return value if isinstance(value, int) else None


def as_sqlstate(value: object) -> str | None:
    return value if isinstance(value, str) and _SQLSTATE.fullmatch(value) else None


def state_type(state: str | None, fallback: type[DatabaseExc]) -> type[DatabaseExc]:
    if state is None:
        return fallback
    return _STATES.get(state) or _STATE_CLASSES.get(state[:2], fallback)
