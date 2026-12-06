"""Database failures shared by the ORM integrations."""

__all__ = [
    "AuthenticationExc",
    "CheckExc",
    "ConflictExc",
    "ConnectionExc",
    "DataExc",
    "DatabaseExc",
    "DeadlockExc",
    "ForeignKeyExc",
    "IntegrityExc",
    "InterruptedExc",
    "LockExc",
    "LockTimeoutExc",
    "MissingObjectExc",
    "MultipleResultsExc",
    "NoResultExc",
    "NotNullExc",
    "PermissionExc",
    "PoolTimeoutExc",
    "QueryTimeoutExc",
    "ReadOnlyExc",
    "ResourceExc",
    "ResultExc",
    "SerializationExc",
    "StatementExc",
    "TransactionExc",
    "UnsupportedOperationExc",
]


class DatabaseExc(Exception):
    """Report a database failure with the diagnostics available to the integration.

    Unknown diagnostic fields are None. The native exception is available as
    the cause. The public message contains no SQL or bound values.
    """

    _message = "Database operation failed."

    def __init__(
        self,
        *,
        dialect: str | None = None,
        native_code: int | str | None = None,
        sqlstate: str | None = None,
        schema: str | None = None,
        table: str | None = None,
        constraint: str | None = None,
        columns: tuple[str, ...] | None = None,
    ) -> None:
        super().__init__()
        self.dialect = dialect
        self.native_code = native_code
        self.sqlstate = sqlstate
        self.schema = schema
        self.table = table
        self.constraint = constraint
        self.columns = columns

    def __str__(self) -> str:
        return self._message


class IntegrityExc(DatabaseExc):
    _message = "Database integrity constraint violated."


class ConflictExc(IntegrityExc):
    _message = "Database key or exclusion constraint conflict."


class ForeignKeyExc(IntegrityExc):
    _message = "Database foreign key constraint violated."


class NotNullExc(IntegrityExc):
    _message = "A required database column received NULL."


class CheckExc(IntegrityExc):
    _message = "Database check constraint violated."


class DataExc(DatabaseExc):
    _message = "Database rejected a value."


class ConnectionExc(DatabaseExc):
    _message = "Database connection failed."


class PoolTimeoutExc(ConnectionExc):
    _message = "Timed out waiting for a pooled database connection."


class AuthenticationExc(ConnectionExc):
    _message = "Database authentication failed."


class PermissionExc(DatabaseExc):
    _message = "Database denied permission."


class StatementExc(DatabaseExc):
    _message = "Database statement failed."


class MissingObjectExc(StatementExc):
    _message = "A database object referenced by the statement does not exist."


class UnsupportedOperationExc(StatementExc):
    _message = "Database operation is unsupported."


class QueryTimeoutExc(DatabaseExc):
    _message = "Database query timed out."


class InterruptedExc(DatabaseExc):
    _message = "Database interrupted the query."


class TransactionExc(DatabaseExc):
    _message = "Database transaction failed."


class SerializationExc(TransactionExc):
    _message = "Database could not serialize the transaction."


class DeadlockExc(TransactionExc):
    _message = "Database detected a deadlock."


class LockExc(DatabaseExc):
    _message = "Database could not acquire a lock."


class LockTimeoutExc(LockExc):
    _message = "Timed out waiting for a database lock."


class ReadOnlyExc(DatabaseExc):
    _message = "Database rejected a write in read-only mode."


class ResourceExc(DatabaseExc):
    _message = "Database resources are exhausted."


class ResultExc(DatabaseExc):
    _message = "Unexpected database result."


class NoResultExc(ResultExc):
    _message = "Expected one database result but received none."


class MultipleResultsExc(ResultExc):
    _message = "Expected at most one database result but received several."
