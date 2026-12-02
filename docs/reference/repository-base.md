# Shared repository base

These executable classes implement common SQL operations. Each backend inherits
the appropriate entity shape and adds its native write contract and builders.
`T` is the entity type; `U` is the UnitOfWork type. Backend constructors name
that UoW explicitly for dependency injection.

`Repo` provides reads and streaming. `IdRepo` adds ID reads
and paging. `TimedRepo` adds time filters;
`RecordRepo` combines both and orders by `created_at`, then `id`.
`Reader` only stores the execution context for application-defined queries.
There are no insert, update, delete or upsert obligations in this base, including
protected native builders. PostgreSQL retains its filtered read overrides.

Code blocks show signatures; `...` replaces implementation bodies. See
[contracts](contracts.md) for abstract obligations and the backend references
for native operations.

## `papilio.infra.db.repos.base`

### `Reader`

```python
class Reader[U: UnitOfWork](ReaderContract[U]):

    def __init__(self, uow: U) -> None:
        ...
```

### `Repo`

```python
class Repo[T: Model, U: UnitOfWork](RepoContract[T]):

    def __init__(self, uow: U) -> None:
        ...

    async def get_all(self) -> Sequence[T]:
        ...

    def get_all_stream(self, batch_size: int=100) -> AsyncIterator[T]:
        ...
```

### `IdRepo`

```python
class IdRepo[T: IdModel, U: UnitOfWork](Repo[T, U], IdRepoContract[T]):

    async def get_by_id(self, id: int) -> T | None:
        ...

    async def get_by_ids(self, ids: Sequence[int]) -> Sequence[T]:
        ...

    async def get_paged(self, limit: int, offset: int=0) -> PagedType[T]:
        ...
```

### `TimedRepo`

```python
class TimedRepo[T: TimedModel, U: UnitOfWork](Repo[T, U], TimedRepoContract[T]):

    def _time_query(self):
        ...

    def _stream_time(self, condition, batch_size: int) -> AsyncIterator[T]:
        ...

    async def _page_time(self, condition, limit: int, offset: int) -> PagedType[T]:
        ...

    def get_stream_range(self, start: datetime, end: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    async def get_paged_range(self, start: datetime, end: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    def get_stream_gt(self, start: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    async def get_paged_gt(self, start: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    def get_stream_ge(self, start: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    async def get_paged_ge(self, start: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    def get_stream_lt(self, end: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    async def get_paged_lt(self, end: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...

    def get_stream_le(self, end: datetime, batch_size: int=100) -> AsyncIterator[T]:
        ...

    async def get_paged_le(self, end: datetime, limit: int, offset: int=0) -> PagedType[T]:
        ...
```

### `RecordRepo`

```python
class RecordRepo[T: Record, U: UnitOfWork](IdRepo[T, U], TimedRepo[T, U], RecordRepoContract[T]):

    def _time_query(self):
        ...
```
