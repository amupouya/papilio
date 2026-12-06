# Tortoise ORM

Install the extra from the Papilio DB checkout. The first example uses SQLite
and its bundled async driver.

```sh
python -m pip install '.[tortoise]'
```

## Create and query an order

Declare models with native Tortoise fields through `papilio_db.tortoise.orm`.
Choose the primary key and defaults in the model. `Repo[Model]` resolves the
model when the repository class is declared. The application opens the
context that supplies the database connection.

Save this as `tortoise_orders.py` and run it. It prints
`1 True ['A-43']`. The app label `shop` identifies this group of models.
The example creates a temporary schema for the SQLite demonstration.

```python
from asyncio import run

from papilio_db.tortoise import transactions
from papilio_db.tortoise.context import open_context
from papilio_db.tortoise.orm import Model, QuerySet, col
from papilio_db.tortoise.repos import Repo


class Order(Model):
    number: col.Field[str] = col.Char(24, primary_key=True)
    paid: col.Field[bool] = col.Bool(default=False)
    memo: col.Field[str | None] = col.Char(80, null=True)


class Orders(Repo[Order]):
    def unpaid(self) -> QuerySet[Order]:
        return self.model.filter(paid=False).order_by("number")


@transactions.atomic()
async def settle(orders: Orders, numbers: list[str]) -> int:
    count = await orders.update_by_pks(numbers, paid=True)
    return count


async def main() -> None:
    async with open_context(
        db_url="sqlite://:memory:",
        modules={"shop": [__name__]},
    ) as context:
        await context.generate_schemas()
        orders = Orders()

        async with transactions.atomic():
            await orders.create_many([Order(number="A-42"), Order(number="A-43")])
            changed = await settle(orders, ["A-42"])
            paid = await orders.get_by_pk("A-42")
            assert paid is not None
            unpaid = await orders.unpaid()
            print(changed, paid.paid, [order.number for order in unpaid])


if __name__ == "__main__":
    run(main())
```

Use [migrations](#migrations-and-discovery) for persistent schemas. The model
can also build and await a native QuerySet directly, with methods such as
`filter()`, `order_by()`, and `select_related()`.

## Transactions, writes, and custom queries

`atomic()` uses the configured default connection. Pass an alias to select
a different connection. Nested `atomic()` calls on the same connection join
the active Papilio transaction. Use `in_transaction()` to request Tortoise's
native nesting behavior, including a savepoint on backends that implement
it. The Tortoise Oracle backend does not implement native savepoint rollback.
Build and await statements within the same transaction. Use `QueryRepo(db)`
with the connection yielded by the transaction when a custom reader must
share it.

```python
from papilio_db.tortoise.context import ping
from papilio_db.tortoise.repos import QueryRepo

async with transactions.atomic() as db:
    reader = QueryRepo(db)
    assert await ping(reader.db)
    changed = await settle(Orders(), ["A-42"])
```

`create()` returns the saved model with the values supplied by the backend.
`create_many()` returns the number of submitted rows after a successful
ordinary bulk insert. For a batch with conflict handling, use the dialect's
results. Update and delete return native affected-row counts.
`update_many(rows, fields=("paid",))` updates distinct values by primary
key. Use `Q` with `get_where`, `find_where`, `update_where` and
`delete_where` to select an alternate key. An absent update keyword leaves
its field untouched. An explicit `None` supplies SQL NULL. Wrap grouped
writes in `atomic()` when they must commit together.

`ping(db)` and `now(db)` run on the supplied connection or the current
default connection. `now()` returns the database timestamp in UTC.

## Database-specific queries

| Backend | Tortoise driver and native capabilities |
| --- | --- |
| SQLite | `aiosqlite`. Use `sqlite.returning(db, stmt, *columns)` on SQLite 3.35 or later. |
| PostgreSQL | `asyncpg` or `psycopg`. Use `postgresql.returning(db, stmt, *columns)` with a statement built by `db.query_class`. The dialect exports `Array`, `Jsonb`, and `TsVector` through `col`. |
| MySQL | `asyncmy` or `aiomysql`. Use `mysql.upsert(stmt, *columns)` with the MySQL 8 row-alias syntax to update on any matching unique key. |
| MariaDB | `asyncmy` or `aiomysql` with a `mysql://` URL. Use `mariadb.upsert(db, stmt, *columns)` for the MariaDB `VALUES(column)` syntax. |
| SQL Server | `asyncodbc` and Microsoft ODBC Driver 18. Use the native cursor from `db.acquire_connection()` to fetch `OUTPUT` rows from update or delete. |
| Oracle | `asyncodbc` and a registered Oracle Instant Client ODBC driver. Provide the service name as the database URL path. Use the native Oracle connection for Oracle-specific SQL. |

Use the backend's query builder and bind values through the native connection.
Native ORM bulk create returns `None` and may leave generated keys unset on
the input objects. Native Tortoise constructors accept keyword arguments and
apply defaults. Add input validation in the application when constructor
keywords need to be checked.

## Optional dependency injection and errors

Install `.[tortoise-dishka]` from the checkout for `ContextProvider(ctx)`. Pass the
context that the application opened to the provider when constructing the
Dishka container. This makes `TortoiseContext` injectable at application scope
without making the container own the pool. Tasks that use model queries must
inherit the active Tortoise context from the task that opened it.

Save this as `tortoise_health.py` beside `tortoise_orders.py`. It prints `True`.

```python
from asyncio import run

from dishka import make_async_container

from papilio_db.tortoise import TortoiseContext, open_context
from papilio_db.tortoise.context import ping
from papilio_db.tortoise.dishka import ContextProvider


async def main() -> None:
    async with open_context(
        db_url="sqlite://:memory:",
        modules={"shop": ["tortoise_orders"]},
    ) as context:
        app = make_async_container(ContextProvider(context))
        try:
            db_context = await app.get(TortoiseContext)
            print(await ping(db_context.db()))
        finally:
            await app.close()


if __name__ == "__main__":
    run(main())
```

Use `handle_errors()` around the operation, including the transaction exit
when the caller needs to catch commit failures. Pass the dialect explicitly
for MariaDB or for errors outside an active context.

```python
from papilio_db.tools.exceptions import ConflictExc
from papilio_db.tortoise.repos import handle_errors

try:
    with handle_errors("postgresql"):
        async with transactions.atomic():
            await Orders().create(Order(number="A-42"))
except ConflictExc as error:
    print(error.constraint, error.columns)
```

## Migrations and discovery

Give each native app config a `models` list, a `default_connection` alias,
and a `migrations` module. Put this in `settings.py` next to
`tortoise_orders.py`, or use [model discovery](discovery.md) to select your
application's modules.

```python
from os import environ

TORTOISE_ORM = {
    "connections": {"default": environ["DATABASE_URL"]},
    "apps": {
        "shop": {
            "models": ["tortoise_orders"],
            "default_connection": "default",
            "migrations": "migrations",
        }
    },
}
```

Run these commands from the same directory. The first revision creates
the order table in `tortoise-orders.db`.

```sh
export DATABASE_URL='sqlite://tortoise-orders.db'
tortoise -c settings.TORTOISE_ORM init
tortoise -c settings.TORTOISE_ORM makemigrations
tortoise -c settings.TORTOISE_ORM migrate
tortoise -c settings.TORTOISE_ORM history
```

At runtime, pass `TORTOISE_ORM` to `open_context()` and start running
queries inside its context. Use the generated migration files to change
the deployed schema.

Inspect revisions with `sqlmigrate` and move back to a named revision with
`downgrade`. For PostgreSQL extensions, add an explicit
`papilio_db.tortoise.migrations.RunSQL` prerequisite before the operations
that depend on it. Tortoise uses its own migration history and schema editors.

For PostgreSQL migrations with Tortoise 1.1.9, configure the CLI with
`asyncpg`. The native migration recorder passes the wrong placeholders
to `psycopg` in that release. Applications can use `psycopg` for their
runtime context on the same database.

On Oracle, use `papilio_db.tortoise.dialects.oracle.Migration` as the base
of a generated revision that adds or restores a column. This adapts the
Oracle column template in Tortoise 1.1.9. The generated operations and
native CLI stay the same.
