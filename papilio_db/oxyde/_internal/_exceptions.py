from collections.abc import Generator
from contextlib import contextmanager

from ...tools.exceptions import (
    CheckExc,
    ConflictExc,
    DatabaseExc,
    ForeignKeyExc,
    IntegrityExc,
    MultipleResultsExc,
    NoResultExc,
    NotNullExc,
    QueryTimeoutExc,
)
from ._native import (
    CheckViolationError,
    ForeignKeyViolationError,
    IntegrityError,
    ManagerError,
    MultipleObjectsReturned,
    NotFoundError,
    NotNullViolationError,
    TransactionTimeoutError,
    UniqueViolationError,
    core,
)

_ERRORS: dict[type[Exception], type[DatabaseExc]] = {
    UniqueViolationError: ConflictExc,
    core.UniqueViolationError: ConflictExc,
    ForeignKeyViolationError: ForeignKeyExc,
    core.ForeignKeyViolationError: ForeignKeyExc,
    NotNullViolationError: NotNullExc,
    core.NotNullViolationError: NotNullExc,
    CheckViolationError: CheckExc,
    core.CheckViolationError: CheckExc,
    IntegrityError: IntegrityExc,
    core.IntegrityError: IntegrityExc,
    NotFoundError: NoResultExc,
    MultipleObjectsReturned: MultipleResultsExc,
    TransactionTimeoutError: QueryTimeoutExc,
    ManagerError: DatabaseExc,
    core.DatabaseError: DatabaseExc,
}


@contextmanager
def handle_errors(*, dialect: str | None = None) -> Generator[None]:
    """Translate native ORM or raw query errors at the caller's boundary."""
    try:
        yield
    except Exception as error:
        translated = _ERRORS.get(type(error))
        if translated is None:
            raise
        raise translated(dialect=dialect) from error
