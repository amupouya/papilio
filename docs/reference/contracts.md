# Repo contracts

[Permuted PostgreSQL fields](../guide/permuted-fields.md) use the same ordinary
repository contracts below; generation does not add repository obligations.

Generated from this checkout. Code blocks show signatures; `...` replaces implementation bodies. These are reference declarations, not standalone executable modules.

Single-underscore methods are protected extension tools. For inherited methods, follow the base class reference. Localized string values use Unicode escapes.

## `papilio.infra.db.repos.contracts.base`

### `ReaderContract`

```python
class ReaderContract[U: UnitOfWork](ABC):
    uow: U

    @abstractmethod
    def __init__(self, uow: U) -> None:
        ...
```

### `RepoContract`

```python
class RepoContract[T: Model](ABC):
    model: type[T]

    @abstractmethod
    async def get_all(self) -> Sequence[T]:
        ...

    @abstractmethod
    def get_all_stream(self, batch_size: int=100) -> AsyncIterator[T]:
        ...
```

### `IdRepoContract`

```python
class IdRepoContract[T: IdModel](RepoContract[T]):

    @abstractmethod
    async def get_by_id(self, id: int) -> T | None:
        ...

    @abstractmethod
    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    @abstractmethod
    async def get_paged(self, limit: int, offset: int=0) -> PagedType[T]:
        ...
```

### `TimedRepoContract`

```python
class TimedRepoContract[T: TimedModel](RepoContract[T]):

    @abstractmethod
    def get_stream_range(self, start: datetime, end: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    @abstractmethod
    async def get_paged_range(self, start: datetime, end: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    @abstractmethod
    def get_stream_gt(self, start: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    @abstractmethod
    async def get_paged_gt(self, start: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    @abstractmethod
    def get_stream_ge(self, start: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    @abstractmethod
    async def get_paged_ge(self, start: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    @abstractmethod
    def get_stream_lt(self, end: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    @abstractmethod
    async def get_paged_lt(self, end: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    @abstractmethod
    def get_stream_le(self, end: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    @abstractmethod
    async def get_paged_le(self, end: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...
```

### `RecordRepoContract`

```python
class RecordRepoContract[T: Record](IdRepoContract[T], TimedRepoContract[T]):
    ...
```

## `papilio.infra.db.repos.contracts.mariadb`

### `MariaDBReaderContract`

```python
class MariaDBReaderContract(ReaderContract[MariaDBUnitOfWork]):

    @abstractmethod
    def __init__(self, uow: MariaDBUnitOfWork) -> None:
        ...
```

### `MariaDBRepoContract`

```python
class MariaDBRepoContract[T: Model](RepoContract[T]):

    @abstractmethod
    async def create(self, data: T) -> T:
        ...

    @abstractmethod
    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...

    @abstractmethod
    def __init__(self, uow: MariaDBUnitOfWork) -> None:
        ...

    @abstractmethod
    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> Subquery:
        ...

    @abstractmethod
    def _upsert_stmt(self, row: Mapping[str, Any], *, update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    def _bulk_upsert_stmt(self, rows: Sequence[Mapping[str, Any]], *, insert_columns: Mapping[str, ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    async def upsert(self, data: T, *, update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> T:
        ...

    @abstractmethod
    async def bulk_upsert(self, data: Sequence[T], *, insert_columns: Mapping[str, ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Sequence[T]:
        ...
```

### `MariaDBIdRepoContract`

```python
class MariaDBIdRepoContract[T: IdModel](MariaDBRepoContract[T], IdRepoContract[T]):

    @abstractmethod
    async def remove_by_id(self, id: int) -> T | None:
        ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> int:
        ...

    @abstractmethod
    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> int:
        ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> int:
        ...

    @abstractmethod
    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> int:
        ...

    @abstractmethod
    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...
```

### `MariaDBTimedRepoContract`

```python
class MariaDBTimedRepoContract[T: TimedModel](MariaDBRepoContract[T], TimedRepoContract[T]):
    ...
```

### `MariaDBRecordRepoContract`

```python
class MariaDBRecordRepoContract[T: Record](MariaDBIdRepoContract[T], MariaDBTimedRepoContract[T], RecordRepoContract[T]):
    ...
```

## `papilio.infra.db.repos.contracts.mssql`

### `MSSQLReaderContract`

```python
class MSSQLReaderContract(ReaderContract[MSSQLUnitOfWork]):

    @abstractmethod
    def __init__(self, uow: MSSQLUnitOfWork) -> None:
        ...
```

### `MSSQLRepoContract`

```python
class MSSQLRepoContract[T: Model](RepoContract[T]):

    @abstractmethod
    async def create(self, data: T) -> T:
        ...

    @abstractmethod
    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...

    @abstractmethod
    def __init__(self, uow: MSSQLUnitOfWork) -> None:
        ...

    @abstractmethod
    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> Values:
        ...
```

### `MSSQLIdRepoContract`

```python
class MSSQLIdRepoContract[T: IdModel](MSSQLRepoContract[T], IdRepoContract[T]):

    @abstractmethod
    async def remove_by_id(self, id: int) -> T | None:
        ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> T | None:
        ...

    @abstractmethod
    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> T | None:
        ...

    @abstractmethod
    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Sequence[T]:
        ...

    @abstractmethod
    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...
```

### `MSSQLTimedRepoContract`

```python
class MSSQLTimedRepoContract[T: TimedModel](MSSQLRepoContract[T], TimedRepoContract[T]):
    ...
```

### `MSSQLRecordRepoContract`

```python
class MSSQLRecordRepoContract[T: Record](MSSQLIdRepoContract[T], MSSQLTimedRepoContract[T], RecordRepoContract[T]):
    ...
```

## `papilio.infra.db.repos.contracts.mysql`

### `MySQLReaderContract`

```python
class MySQLReaderContract(ReaderContract[MySQLUnitOfWork]):

    @abstractmethod
    def __init__(self, uow: MySQLUnitOfWork) -> None:
        ...
```

### `MySQLRepoContract`

```python
class MySQLRepoContract[T: Model](RepoContract[T]):

    @abstractmethod
    async def create(self, data: T) -> T:
        ...

    @abstractmethod
    def __init__(self, uow: MySQLUnitOfWork) -> None:
        ...

    @abstractmethod
    def _bulk_insert_stmt(self, rows: Sequence[Mapping[str, Any]], *, insert_columns: Mapping[str, ColumnClause[Any]]) -> Insert:
        ...

    @abstractmethod
    async def bulk_insert(self, data: Sequence[T], *, insert_columns: Mapping[str, ColumnClause[Any]]) -> int:
        ...

    @abstractmethod
    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> Subquery:
        ...

    @abstractmethod
    def _upsert_stmt(self, row: Mapping[str, Any], *, update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    def _bulk_upsert_stmt(self, rows: Sequence[Mapping[str, Any]], *, insert_columns: Mapping[str, ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    async def upsert(self, data: T, *, update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> int:
        ...

    @abstractmethod
    async def bulk_upsert(self, data: Sequence[T], *, insert_columns: Mapping[str, ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> int:
        ...
```

### `MySQLIdRepoContract`

```python
class MySQLIdRepoContract[T: IdModel](MySQLRepoContract[T], IdRepoContract[T]):

    @abstractmethod
    async def remove_by_id(self, id: int) -> int:
        ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> int:
        ...

    @abstractmethod
    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> int:
        ...

    @abstractmethod
    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> int:
        ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> int:
        ...

    @abstractmethod
    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> int:
        ...

    @abstractmethod
    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...
```

### `MySQLTimedRepoContract`

```python
class MySQLTimedRepoContract[T: TimedModel](MySQLRepoContract[T], TimedRepoContract[T]):
    ...
```

### `MySQLRecordRepoContract`

```python
class MySQLRecordRepoContract[T: Record](MySQLIdRepoContract[T], MySQLTimedRepoContract[T], RecordRepoContract[T]):
    ...
```

## `papilio.infra.db.repos.contracts.oracle`

### `OracleReaderContract`

```python
class OracleReaderContract(ReaderContract[OracleUnitOfWork]):

    @abstractmethod
    def __init__(self, uow: OracleUnitOfWork) -> None:
        ...
```

### `OracleRepoContract`

```python
class OracleRepoContract[T: Model](RepoContract[T]):

    @abstractmethod
    async def create(self, data: T) -> T:
        ...

    @abstractmethod
    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...

    @abstractmethod
    def __init__(self, uow: OracleUnitOfWork) -> None:
        ...

    @abstractmethod
    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> Subquery:
        ...
```

### `OracleIdRepoContract`

```python
class OracleIdRepoContract[T: IdModel](OracleRepoContract[T], IdRepoContract[T]):

    @abstractmethod
    async def remove_by_id(self, id: int) -> T | None:
        ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> T | None:
        ...

    @abstractmethod
    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> T | None:
        ...

    @abstractmethod
    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Sequence[T]:
        ...

    @abstractmethod
    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...
```

### `OracleTimedRepoContract`

```python
class OracleTimedRepoContract[T: TimedModel](OracleRepoContract[T], TimedRepoContract[T]):
    ...
```

### `OracleRecordRepoContract`

```python
class OracleRecordRepoContract[T: Record](OracleIdRepoContract[T], OracleTimedRepoContract[T], RecordRepoContract[T]):
    ...
```

## `papilio.infra.db.repos.contracts.postgresql`

### `PGReaderContract`

```python
class PGReaderContract(ReaderContract[PGUnitOfWork]):

    @abstractmethod
    def __init__(self, uow: PGUnitOfWork) -> None:
        ...
```

### `PGRepoContract`

```python
class PGRepoContract[T: Model](RepoContract[T]):

    @abstractmethod
    async def create(self, data: T) -> T:
        ...

    @abstractmethod
    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...

    @abstractmethod
    def __init__(self, uow: PGUnitOfWork) -> None:
        ...

    @abstractmethod
    def _upsert_stmt(self, row: Mapping[str, Any], *, conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    def _bulk_upsert_stmt(self, rows: Sequence[Mapping[str, Any]], *, insert_columns: Mapping[str, ColumnClause[Any]], conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    async def upsert(self, data: T, *, conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> T:
        ...

    @abstractmethod
    async def bulk_upsert(self, data: Sequence[T], *, insert_columns: Mapping[str, ColumnClause[Any]], conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Sequence[T]:
        ...

    @abstractmethod
    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Sequence[ColumnClause[Any]], name: str='incoming') -> Values:
        ...

    @abstractmethod
    def _bulk_update_stmt(self, rows: Sequence[Mapping[str, Any]], *, key_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]]) -> Update:
        ...

    @abstractmethod
    async def bulk_update(self, rows: Sequence[Mapping[str, Any]], *, key_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]]) -> Sequence[T]:
        ...

    @abstractmethod
    async def get_one(self, *where: ColumnElement[bool]) -> T | None:
        ...

    @abstractmethod
    async def get_all(self, *where: ColumnElement[bool]) -> Sequence[T]:
        ...

    @abstractmethod
    def get_all_stream(self, batch_size: int=100, *, where: Sequence[ColumnElement[bool]]=()) -> AsyncIterator[T]:
        ...

    @abstractmethod
    async def exists(self, *where: ColumnElement[bool]) -> bool:
        ...

    @abstractmethod
    async def count(self, *where: ColumnElement[bool]) -> int:
        ...

    @abstractmethod
    async def get_page(self, *, order_by: Sequence[ColumnElement[Any]], limit: int, offset: int=0, where: Sequence[ColumnElement[bool]]=()) -> PagedType[T]:
        ...

    @abstractmethod
    async def update(self, where: ColumnElement[bool], changes: Mapping[str, Any]) -> Sequence[T]:
        ...

    @abstractmethod
    async def remove(self, where: ColumnElement[bool]) -> Sequence[T]:
        ...
```

### `PGIdRepoContract`

```python
class PGIdRepoContract[T: IdModel](PGRepoContract[T], IdRepoContract[T]):

    @abstractmethod
    async def remove_by_id(self, id: int) -> T | None:
        ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> T | None:
        ...

    @abstractmethod
    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> T | None:
        ...
```

### `PGTimedRepoContract`

```python
class PGTimedRepoContract[T: TimedModel](PGRepoContract[T], TimedRepoContract[T]):
    ...
```

### `PGRecordRepoContract`

```python
class PGRecordRepoContract[T: Record](PGIdRepoContract[T], PGTimedRepoContract[T], RecordRepoContract[T]):
    ...
```

## `papilio.infra.db.repos.contracts.sqlite`

### `SQLiteReaderContract`

```python
class SQLiteReaderContract(ReaderContract[SQLiteUnitOfWork]):

    @abstractmethod
    def __init__(self, uow: SQLiteUnitOfWork) -> None:
        ...
```

### `SQLiteRepoContract`

```python
class SQLiteRepoContract[T: Model](RepoContract[T]):

    @abstractmethod
    async def create(self, data: T) -> T:
        ...

    @abstractmethod
    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...

    @abstractmethod
    def __init__(self, uow: SQLiteUnitOfWork) -> None:
        ...

    @abstractmethod
    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> CTE:
        ...

    @abstractmethod
    def _upsert_stmt(self, row: Mapping[str, Any], *, conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    def _bulk_upsert_stmt(self, rows: Sequence[Mapping[str, Any]], *, insert_columns: Mapping[str, ColumnClause[Any]], conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    @abstractmethod
    async def upsert(self, data: T, *, conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> T:
        ...

    @abstractmethod
    async def bulk_upsert(self, data: Sequence[T], *, insert_columns: Mapping[str, ColumnClause[Any]], conflict_columns: Sequence[ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Sequence[T]:
        ...
```

### `SQLiteIdRepoContract`

```python
class SQLiteIdRepoContract[T: IdModel](SQLiteRepoContract[T], IdRepoContract[T]):

    @abstractmethod
    async def remove_by_id(self, id: int) -> T | None:
        ...

    @abstractmethod
    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> T | None:
        ...

    @abstractmethod
    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> Sequence[T]:
        ...

    @abstractmethod
    async def update_row_by_id(self, id: int, data: T) -> T | None:
        ...

    @abstractmethod
    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Sequence[T]:
        ...

    @abstractmethod
    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...
```

### `SQLiteTimedRepoContract`

```python
class SQLiteTimedRepoContract[T: TimedModel](SQLiteRepoContract[T], TimedRepoContract[T]):
    ...
```

### `SQLiteRecordRepoContract`

```python
class SQLiteRecordRepoContract[T: Record](SQLiteIdRepoContract[T], SQLiteTimedRepoContract[T], RecordRepoContract[T]):
    ...
```
