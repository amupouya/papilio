# mariadb

Generated from this checkout. Code blocks show signatures; `...` replaces implementation bodies. These are reference declarations, not standalone executable modules.

Single-underscore methods are protected extension tools. For inherited methods, follow the base class reference. Localized string values use Unicode escapes.

Shared implementations: [repository base](repository-base.md). Abstract obligations: [backend contracts](contracts.md).

## `papilio.infra.db.repos.mariadb`

### `MariaDBReader`

```python
class MariaDBReader(Reader[MariaDBUnitOfWork], MariaDBReaderContract):

    def __init__(self, uow: MariaDBUnitOfWork) -> None:
        ...
```

### `MariaDBRepo`

```python
class MariaDBRepo[T: Model](Repo[T, MariaDBUnitOfWork], MariaDBRepoContract[T]):

    def __init__(self, uow: MariaDBUnitOfWork):
        ...

    def _upsert_stmt(self, row: Mapping[str, Any], *, update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    def _bulk_upsert_stmt(self, rows: Sequence[Mapping[str, Any]], *, insert_columns: Mapping[str, ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Insert:
        ...

    async def upsert(self, data: T, *, update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> T:
        ...

    async def bulk_upsert(self, data: Sequence[T], *, insert_columns: Mapping[str, ColumnClause[Any]], update_columns: Sequence[ColumnClause[Any]], changes: Mapping[ColumnClause[Any], Any] | None=None) -> Sequence[T]:
        ...

    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> Subquery:
        ...

    async def create(self, data: T) -> T:
        ...

    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...
```

### `MariaDBIdRepo`

```python
class MariaDBIdRepo[T: IdModel](MariaDBRepo[T], IdRepo[T, MariaDBUnitOfWork], MariaDBIdRepoContract[T]):

    async def remove_by_id(self, id: int) -> T | None:
        ...

    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> int:
        ...

    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> int:
        ...

    async def update_row_by_id(self, id: int, data: T) -> int:
        ...

    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...

    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> int:
        ...
```

### `MariaDBTimedRepo`

```python
class MariaDBTimedRepo[T: TimedModel](MariaDBRepo[T], TimedRepo[T, MariaDBUnitOfWork], MariaDBTimedRepoContract[T]):
    ...
```

### `MariaDBRecordRepo`

```python
class MariaDBRecordRepo[T: Record](MariaDBIdRepo[T], MariaDBTimedRepo[T], RecordRepo[T, MariaDBUnitOfWork], MariaDBRecordRepoContract[T]):
    ...
```
