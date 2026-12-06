# Oxyde

Install the independently selectable Oxyde integration from the Papilio DB
checkout with Python 3.13 or later. Oxyde supplies the async database drivers.

```sh
python -m pip install '.[oxyde]'
```

| Database | Example URL | Migration `DIALECT` |
| --- | --- | --- |
| SQLite | `sqlite://orders.db?mode=rwc` or `sqlite::memory:` | `sqlite` |
| PostgreSQL | `postgresql://user:password@localhost/orders` | `postgres` |
| MySQL | `mysql://user:password@localhost/orders` | `mysql` |

## Models, pools, and transactions

Save this as `oxyde_orders.py` and run it to print `['A']`. It creates a
temporary SQLite schema. Use migrations to manage persistent schema.

```python
from asyncio import run

from papilio_db.oxyde import open_pool, transactions
from papilio_db.oxyde.orm import Field, Model, create_tables


class Order(Model):
    id: int | None = Field(default=None, db_pk=True)
    number: str = Field(db_unique=True, max_length=32)
    paid: bool = False

    class Meta:
        is_table = True
        table_name = "orders"


async def main() -> None:
    async with open_pool("sqlite::memory:", name="orders") as pool:
        await create_tables(pool)
        async with transactions.atomic(using=pool.name):
            await Order.objects.create(number="A", using=pool.name)
            stmt = Order.objects.filter(paid=False)
            orders = await stmt.all(using=pool.name)
            print([order.number for order in orders])


if __name__ == "__main__":
    run(main())
```

Open the pool once at the application boundary. `open_pool()` accepts native
`PoolSettings` and rejects a name already registered in the process. Omitting
the name uses Oxyde's native default. Callers with an existing native
`AsyncDatabase` can use it directly.

`atomic()` commits on success and rolls back on error. Nested `atomic()`
calls for the same pool in the same task join that transaction. Use
`begin_nested()` for a native savepoint inside an active transaction. Both
also work as decorators, and yield a native `AsyncTransaction` when used as
context managers. Pass `using=pool.name` to native queries, or
`client=transaction` when you have the yielded transaction. Child tasks have
their own transaction state.

## Errors and write results

The model manager builds a query before database I/O. For example, inside
the open pool from the first example, build a query and pass the alias when
you execute it.

```python
stmt = Order.objects.filter(number="A")
order = await stmt.get(using=pool.name)
updated = await stmt.update(paid=True, using=pool.name)
print(order.number, updated)
```

The snippet prints `A 1` on a fresh run of the first example. Use a unique
condition with `get()` when one record is expected. Use `all()` for a list,
`first()` for an optional first result, and `count()` for a scalar count.
The same query object can hold filters, ordering, and a limit before
execution.

For a foreign key, annotate the relationship with the related model,
such as `customer: Customer | None = Field(default=None)` on `Order`.
Oxyde supplies the `customer_id` field. Pass `customer_id=customer.id`
when creating the order, then use `Order.objects.filter(...).join("customer")`
to load the related model in the query.

`handle_errors()` is an explicit boundary for both model operations and
parameterized `execute_raw()`. For example, wrap a transaction in
`with handle_errors(dialect=pool.backend):` and catch `ConflictExc` from
`papilio_db.tools.exceptions` outside that boundary. The native error remains
available as the cause. Oxyde does not expose structured constraint names or
columns, so these attributes are left unset.

`create()` returns the created model. `update()`, `delete()`, and
`bulk_update()` normally return a count. `update(returning=True)`
returns models, using MySQL's native Oxyde emulation when selected.
`execute_raw()` accepts `$1`, `$2`, and so on for PostgreSQL, and `?`
placeholders for SQLite and MySQL. Use it for dialect-specific SQL such as
upsert while Oxyde's `upsert()` is unimplemented.

Oxyde 0.9 may discard explicit values in a `bulk_create()` batch when models
have different field sets. MySQL may also return incorrect generated IDs
when the auto-increment step exceeds one. Use single-row `create()` for these
cases. `atomic()` can wrap multiple creates in one transaction.

For an explicit SQL projection, use `execute_raw()` with bound parameters.
This SQLite example selects the same order within the open pool.

```python
from papilio_db.oxyde import execute_raw

stmt = "SELECT number FROM orders WHERE number = ?"
rows = await execute_raw(stmt, ["A"], using=pool.name)
print(rows)
```

It prints `[{'number': 'A'}]`. Use `$1` in that statement on PostgreSQL.

## Dishka

Install `.[oxyde-dishka]`, then pass the open pool to
`papilio_db.oxyde.dishka.PoolProvider`. It provides `AsyncDatabase` at
`Scope.APP`. Close the Dishka container before leaving the owning pool
context. Services choose their own transaction boundaries.

```python
from asyncio import run

from dishka import make_async_container

from papilio_db.oxyde import AsyncDatabase, execute_raw, open_pool
from papilio_db.oxyde.dishka import PoolProvider


async def main() -> None:
    async with open_pool("sqlite::memory:", name="health") as pool:
        app = make_async_container(PoolProvider(pool))
        try:
            db = await app.get(AsyncDatabase)
            rows = await execute_raw("SELECT 1 AS alive", using=db.name)
            print(rows)
        finally:
            await app.close()


if __name__ == "__main__":
    run(main())
```

The example prints `[{'alive': 1}]`. Dishka resolves the same
application-owned pool throughout the container lifetime.

## Migrations and discovery

Put the application settings in an `oxyde_config.py` file beside
`oxyde_orders.py` from the first example. This configuration creates a
SQLite file. Use the table above to select the URL form and migration
dialect for PostgreSQL or MySQL.

```python
MODELS = ["oxyde_orders"]
DATABASES = {"default": "sqlite://oxyde-orders.db?mode=rwc"}
DIALECT = "sqlite"
```

Use [model discovery](discovery.md) to populate `MODELS` across features.
Oxyde's own CLI manages migration files and can generate Python typing
stubs next to the model modules.

```sh
oxyde makemigrations --name initial
oxyde sqlmigrate 0001_initial
```

Apply migrations through Oxyde's async API with a managed pool so shutdown
closes the native connections. For example, save this as `migrate.py` and run
it from the directory containing `oxyde_config.py`.

```python
from asyncio import run

from oxyde_config import DATABASES

from papilio_db.oxyde import open_pool
from papilio_db.oxyde.migrations import apply_migrations


async def main() -> None:
    async with open_pool(DATABASES["default"], name="migrations") as pool:
        applied = await apply_migrations(db_alias=pool.name)
        print(applied)


if __name__ == "__main__":
    run(main())
```

For rollback, use `rollback_migrations(steps=1, db_alias=pool.name)` inside
the same pool boundary. Reopen application pools after migrations that change
query result columns so their native prepared statements are rebuilt.

Oxyde 0.9's Rust extension can exit abnormally while
a short-lived Python 3.13 migration process is shutting down, including after
a migration has been recorded. Check the migration journal before retrying
if a process exits abnormally.

[Oxyde queries](https://oxyde.fatalyst.dev/0.9/guide/queries/) ·
[Oxyde migrations](https://oxyde.fatalyst.dev/0.9/guide/migrations/)
