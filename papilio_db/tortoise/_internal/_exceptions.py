from collections.abc import Generator
from contextlib import contextmanager
from re import compile

from ..._internal._diagnostics import as_str
from ..._internal.dialects import mariadb, mssql, mysql, oracle, postgresql, sqlite
from ...tools.exceptions import (
    ConflictExc,
    ConnectionExc,
    DatabaseExc,
    IntegrityExc,
    MultipleResultsExc,
    NoResultExc,
    PoolTimeoutExc,
    TransactionExc,
    UnsupportedOperationExc,
)
from ..context import current_db
from ._native import (
    ConfigurationError,
    DBConnectionError,
    DoesNotExist,
    IntegrityError,
    MultipleObjectsReturned,
    ObjectDoesNotExistError,
    OperationalError,
    TransactionManagementError,
    UnSupportedError,
)

_DECODERS = {
    "mariadb": mariadb.decode,
    "mssql": mssql.decode,
    "mysql": mysql.decode,
    "oracle": oracle.decode_odbc,
    "postgresql": postgresql.decode,
    "sqlite": sqlite.decode,
}
_DRIVERS = {
    "asyncmy": "mysql",
    "aiomysql": "mysql",
    "asyncpg": "postgresql",
    "psycopg": "postgresql",
    "psycopg_pool": "postgresql",
    "pymysql": "mysql",
    "sqlite3": "sqlite",
    "pyodbc": None,
}
_KEY_COLUMNS = compile(r"Key \(([a-zA-Z_][\w$]*(?:, [a-zA-Z_][\w$]*)*)\)=")


@contextmanager
def handle_errors(
    dialect: str | None = None, /, *, connection_name: str | None = None
) -> Generator[None]:
    """Translate native errors from one operation into Papilio database errors."""
    try:
        yield
    except Exception as error:
        translated = _translate(error, dialect, connection_name)
        if translated is None:
            raise
        raise translated from error


def _translate(
    error: Exception, dialect: str | None, connection_name: str | None
) -> DatabaseExc | None:
    fallback = _fallback(error)
    if fallback is None and type(error).__module__.partition(".")[0] not in _DRIVERS:
        return None
    original = _driver_error(error)

    if dialect is None:
        try:
            dialect = current_db(connection_name).capabilities.dialect
        except ConfigurationError:
            if original is not None:
                dialect = _DRIVERS[type(original).__module__.partition(".")[0]]
    if dialect == "postgres":
        dialect = "postgresql"

    decoder = _DECODERS.get(dialect) if dialect is not None else None
    exc_type = fallback or DatabaseExc
    if original is None or decoder is None:
        return exc_type(dialect=dialect)
    if type(original).__module__.startswith("psycopg_pool"):
        if type(original).__name__ == "PoolTimeout":
            exc_type = PoolTimeoutExc
        else:
            exc_type = ConnectionExc
    result = decoder(original, exc_type)
    if dialect == "postgresql" and isinstance(result, ConflictExc):
        diag: object = getattr(original, "diag", None)
        detail = as_str(getattr(original, "detail", None)) or as_str(
            getattr(diag, "message_detail", None)
        )
        columns = _KEY_COLUMNS.match(detail) if detail else None
        if result.columns is None and columns is not None:
            result.columns = tuple(columns[1].split(", "))
    return result


def _fallback(error: Exception) -> type[DatabaseExc] | None:
    match error:
        case DoesNotExist() | ObjectDoesNotExistError():
            return NoResultExc
        case MultipleObjectsReturned():
            return MultipleResultsExc
        case IntegrityError():
            return IntegrityExc
        case DBConnectionError():
            return ConnectionExc
        case TransactionManagementError():
            return TransactionExc
        case UnSupportedError():
            return UnsupportedOperationExc
        case OperationalError():
            return DatabaseExc
        case _:
            return None


def _driver_error(error: Exception) -> BaseException | None:
    current: BaseException | None = error
    seen: set[int] = set()
    while current is not None and id(current) not in seen:
        if type(current).__module__.partition(".")[0] in _DRIVERS:
            return current
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    return None
