from ...tools.exceptions import (
    CheckExc,
    ConflictExc,
    ConnectionExc,
    DatabaseExc,
    ForeignKeyExc,
    InterruptedExc,
    LockExc,
    MissingObjectExc,
    NotNullExc,
    PermissionExc,
)
from .._diagnostics import as_sqlstate, as_str, state_type

_CODES: dict[str, type[DatabaseExc]] = {
    "23502": NotNullExc,
    "23503": ForeignKeyExc,
    "23505": ConflictExc,
    "23514": CheckExc,
    "23P01": ConflictExc,
    "42501": PermissionExc,
    "42703": MissingObjectExc,
    "42883": MissingObjectExc,
    "42P01": MissingObjectExc,
    "42P02": MissingObjectExc,
    "55P03": LockExc,
    "57014": InterruptedExc,
    "57P01": ConnectionExc,
    "57P02": ConnectionExc,
    "57P03": ConnectionExc,
}


def decode(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    # SQLAlchemy's asyncpg adapter copies SQLSTATE and chains the native error.
    # Psycopg exposes protocol fields through diag on the original error.
    source = error.__cause__ or error
    diag: object = getattr(error, "diag", None) or source
    state = (
        as_sqlstate(getattr(error, "sqlstate", None))
        or as_sqlstate(getattr(error, "pgcode", None))
        or as_sqlstate(getattr(source, "sqlstate", None))
    )
    category = _CODES.get(state) if state else None
    exc = category or state_type(state, fallback)
    column = as_str(getattr(diag, "column_name", None))
    return exc(
        dialect="postgresql",
        native_code=state,
        sqlstate=state,
        schema=as_str(getattr(diag, "schema_name", None)),
        table=as_str(getattr(diag, "table_name", None)),
        constraint=as_str(getattr(diag, "constraint_name", None)),
        columns=(column,) if column else None,
    )
