# oracle

Generated from this checkout. Code blocks show signatures; `...` replaces implementation bodies. These are reference declarations, not standalone executable modules.

Single-underscore methods are protected extension tools. For inherited methods, follow the base class reference. Localized string values use Unicode escapes.

Shared implementations: [repository base](repository-base.md). Abstract obligations: [backend contracts](contracts.md).

## `papilio.infra.db.repos.oracle`

### `OracleReader`

```python
class OracleReader(Reader[OracleUnitOfWork], OracleReaderContract):

    def __init__(self, uow: OracleUnitOfWork) -> None:
        ...
```

### `OracleRepo`

```python
class OracleRepo[T: Model](Repo[T, OracleUnitOfWork], OracleRepoContract[T]):

    def __init__(self, uow: OracleUnitOfWork):
        ...

    def _values_grid(self, rows: Sequence[Mapping[str, Any]], *, columns: Mapping[str, ColumnClause[Any]], name: str='incoming') -> Subquery:
        ...

    async def create(self, data: T) -> T:
        ...

    async def bulk_create(self, data: Sequence[T]) -> Sequence[T]:
        ...
```

### `OracleIdRepo`

```python
class OracleIdRepo[T: IdModel](OracleRepo[T], IdRepo[T, OracleUnitOfWork], OracleIdRepoContract[T]):

    async def remove_by_id(self, id: int) -> T | None:
        ...

    async def remove_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    async def update_by_id(self, id: int, changes: Mapping[str, Any]) -> T | None:
        ...

    async def update_by_ids(self, ids: Sequence[int], changes: Mapping[str, Any]) -> Sequence[T]:
        ...

    async def update_row_by_id(self, id: int, data: T) -> T | None:
        ...

    def _bulk_update_stmt(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Update:
        ...

    async def bulk_update(self, data: Sequence[T], *, update_columns: Mapping[str, ColumnClause[Any]]) -> Sequence[T]:
        ...
```

### `OracleTimedRepo`

```python
class OracleTimedRepo[T: TimedModel](OracleRepo[T], TimedRepo[T, OracleUnitOfWork], OracleTimedRepoContract[T]):
    ...
```

### `OracleRecordRepo`

```python
class OracleRecordRepo[T: Record](OracleIdRepo[T], OracleTimedRepo[T], RecordRepo[T, OracleUnitOfWork], OracleRecordRepoContract[T]):
    ...
```
