from collections.abc import Generator
from contextlib import contextmanager

from ..._internal.dialects import mariadb, mssql, mysql, oracle, postgresql, sqlite
from ...tools.exceptions import (
    ConflictExc,
    ConnectionExc,
    DatabaseExc,
    DataExc,
    IntegrityExc,
    MultipleResultsExc,
    NoResultExc,
    PoolTimeoutExc,
    StatementExc,
    UnsupportedOperationExc,
)
from ..engine._native import AsyncEngine, event
from ._native import (
    Column,
    DataError,
    DBAPIError,
    Delete,
    Dialect,
    DisconnectionError,
    ExceptionContext,
    Executable,
    Insert,
    IntegrityError,
    MultipleResultsFound,
    NoResultFound,
    NotSupportedError,
    PoolTimeoutError,
    PrimaryKeyConstraint,
    ProgrammingError,
    StatementError,
    Table,
    UniqueConstraint,
    UnsupportedCompilationError,
    Update,
)

_DECODERS = {
    "postgresql": postgresql.decode,
    "sqlite": sqlite.decode,
    "mysql": mysql.decode,
    "mariadb": mariadb.decode,
    "mssql": mssql.decode,
    "oracle": oracle.decode,
}


def _fallback(error: StatementError) -> type[DatabaseExc]:
    match error:
        case IntegrityError():
            return IntegrityExc
        case DataError():
            return DataExc
        case NotSupportedError():
            return UnsupportedOperationExc
        case ProgrammingError():
            return StatementExc
        case DBAPIError():
            return DatabaseExc
        case _:
            return StatementExc


def _conflict_columns(
    stmt: Executable | None, exc: ConflictExc, dialect: Dialect
) -> tuple[str, ...] | None:
    if (
        exc.constraint is None
        or not isinstance(stmt, Insert | Update | Delete)
        or not isinstance(stmt.table, Table)
    ):
        return None

    table = stmt.table
    schema = table.schema or dialect.default_schema_name
    if exc.table != table.name or exc.schema != schema:
        return None

    for constraint in table.constraints:
        if constraint.name == exc.constraint and isinstance(
            constraint, PrimaryKeyConstraint | UniqueConstraint
        ):
            return tuple(column.name for column in constraint.columns)

    for index in table.indexes:
        if not index.unique or index.name != exc.constraint:
            continue
        columns: list[str] = []
        for expression in index.expressions:
            if not isinstance(expression, Column) or expression.table is not table:
                return None
            columns.append(expression.name)
        return tuple(columns) or None
    return None


def translate_error(context: ExceptionContext) -> DatabaseExc | None:
    if context.is_pre_ping or getattr(context, "chained_exception", None) is not None:
        # Keep native pre-ping retries and respect an earlier error handler.
        return None
    error = context.sqlalchemy_exception
    original = context.original_exception
    if error is None or error is original or not isinstance(original, Exception):
        return None

    dialect = context.dialect
    name = dialect.name
    if name == "mysql" and getattr(dialect, "is_mariadb", False):
        name = "mariadb"

    fallback = _fallback(error)
    decode = _DECODERS.get(name)
    exc = decode(original, fallback) if decode is not None else fallback(dialect=name)
    if context.is_disconnect and not isinstance(exc, ConnectionExc):
        return ConnectionExc(
            dialect=name, native_code=exc.native_code, sqlstate=exc.sqlstate
        )

    if name == "postgresql" and isinstance(exc, ConflictExc) and exc.columns is None:
        execution = context.execution_context
        if execution is not None:
            exc.columns = _conflict_columns(execution.invoked_statement, exc, dialect)
    return exc


def enable_exceptions(engine: AsyncEngine, /) -> None:
    """Enable typed database errors on an application-owned async engine."""
    target = engine.sync_engine
    if not event.contains(target, "handle_error", translate_error):
        event.listen(target, "handle_error", translate_error, retval=True)


@contextmanager
def handle_errors() -> Generator[None]:
    """Translate pool, compilation, and result errors outside the engine hook."""
    try:
        yield
    except PoolTimeoutError as error:
        raise PoolTimeoutExc() from error
    except DisconnectionError as error:
        raise ConnectionExc() from error
    except UnsupportedCompilationError as error:
        raise UnsupportedOperationExc() from error
    except NoResultFound as error:
        raise NoResultExc() from error
    except MultipleResultsFound as error:
        raise MultipleResultsExc() from error
