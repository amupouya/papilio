# Build a feature with SQLAlchemy

Run the [SQLite quickstart](README.md#quickstart) first. It creates `orders.py`
with an `Order` model and an `Orders` repository. The examples on this page use
the same SQLAlchemy extra. [Database URLs and async drivers](databases.md)

## Choose the application boundary

| Object | Responsibility | Lifetime |
| --- | --- | --- |
| `Engine` | Reuse a native connection pool and configure the session factory | One per database at the application boundary |
| `AsyncSession` | Execute statements and hold transaction state | One per request, command, or independent task |
| `Repo`, `IdRepo`, or `QueryRepo` | Run queries using the session supplied by the caller | Within the session that created it |

Open the native engine from a URL with `Engine(url)` or pass an existing native
async engine to `Engine(native_engine)`. A URL creates an owned engine and
enables Papilio's database error translation. An existing engine is borrowed,
so its owner controls disposal. Use `engine.native` for operations that need a
native connection, such as schema setup. Use `open_async_engine()` when
working directly with native connections.

For a database URL that uses a queue pool, pass native SQLAlchemy settings
through the same constructor, for example
`Engine(url, pool_pre_ping=True, pool_size=10)`. Use
`papilio_db.sqlalchemy.EngineOptions` when storing those settings in a
separate dictionary. Driver-specific values still go in `connect_args`.

Use `async with engine.session() as db` to open a session and own transaction
boundaries yourself. Use `async with engine.session_factory.begin() as db`
to commit on successful exit and roll back on error. Keep concurrent tasks
on separate sessions. [Session probes and errors](databases.md#check-a-session)

## Define typed fields and relationships

Declare your key and column defaults on the model. `Mapped[T]` describes what
Python reads from the column, while `col` configures the native SQL type and
constraints. Dialect-specific column modules expose types such as
`postgresql.col.Jsonb` and `mysql.col.VarChar`. Exact SQL types use the
`Sql` prefix when they share a name with a generic type.

This example uses a foreign key and explicit async loading. Save it as
`customers.py` and run `python customers.py` to print `1 2`.

```python
from __future__ import annotations

from asyncio import run
from collections.abc import Sequence

from papilio_db.sqlalchemy import Engine, insert, select
from papilio_db.sqlalchemy.orm import Mapped, Model, col, rel, selectinload
from papilio_db.sqlalchemy.repos import QueryRepo


class Customer(Model):
    __tablename__ = "customers"

    id: Mapped[int] = col.Int(primary_key=True)
    orders: Mapped[list[CustomerOrder]] = rel(back_populates="customer", lazy="raise")


class CustomerOrder(Model):
    __tablename__ = "customer_orders"

    id: Mapped[int] = col.Int(primary_key=True)
    customer_id: Mapped[int] = col.Int(col.FK("customers.id"), index=True)
    customer: Mapped[Customer] = rel(back_populates="orders", lazy="raise")


class CustomerOrders(QueryRepo):
    async def order_ids(self, customer_id: int) -> Sequence[int]:
        stmt = (
            select(CustomerOrder.id)
            .join(CustomerOrder.customer)
            .where(Customer.id == customer_id)
        )
        ids = await self.db.scalars(stmt)
        return ids.all()


async def main() -> None:
    async with Engine("sqlite+aiosqlite://") as engine:
        async with engine.native.begin() as connection:
            await connection.run_sync(Model.metadata.create_all)

        async with engine.session_factory.begin() as db:
            await db.execute(insert(Customer).values(id=1))
            order = CustomerOrder(id=2, customer_id=1)
            await db.execute(insert(CustomerOrder).values(order.asrow()))

        async with engine.session() as db:
            stmt = select(Customer).options(selectinload(Customer.orders))
            customer = await db.scalar(stmt)
            assert customer is not None
            reader = CustomerOrders(db)
            assert await reader.order_ids(customer.id) == [2]
            print(customer.id, customer.orders[0].id)


if __name__ == "__main__":
    run(main())
```

`lazy="raise"` makes a missing loader visible at the point of use. For
queries that join a collection with `joinedload()`, call `unique()` on the
result before consuming its rows. To enforce foreign keys on SQLite, enable
`PRAGMA foreign_keys=ON` on each connection. `asrow()` returns the assigned
or loaded mapped column values for a statement. Use a fresh model instance
to express a partial update. Omitted fields stay untouched, and an explicit
`None` supplies SQL NULL for a nullable column. A loaded model can contain
many assigned values, so pass only the fields you intend to change.

## Choose a repository and result contract

| Repository | Use it for | Write results |
| --- | --- | --- |
| `repos.QueryRepo` | Join tables, aggregates, and queries across features | Your statement determines the result |
| `repos.Repo[Order]` | Portable operations with explicit mapped columns as keys | Native counts for single create, update, and delete. Bulk create returns the input count on success |
| `repos.IdRepo[Order]` | Portable `get_by_id`, `update_by_id`, `delete_by_id`, and plural variants | Same count-based contract |
| `postgresql.Repo[Order]`, `sqlite.Repo[Order]`, and their `IdRepo` variants | Native row-returning writes | Created models, affected models, or `None` for a missing single-row update or delete |

If your model has a unique `number` column, use
`get_by_key(Order.number, value)` to look up that business key. Use
`get_by_keys()` for several keys. Add an explicit
`order_by()` to a statement when the result order matters. Repositories
participate in the caller's transaction.

Use `update_by_ids(ids, Order(paid=True))` to apply the same change to several
IDs. For a different value per key, PostgreSQL's `update_many()` uses
`UPDATE ... FROM (VALUES ...)`. Pass the mapped columns that match rows in
`keys` and the mapped columns to write in `update`. The PostgreSQL dialect also exposes
`upsert()` and `upsert_many()` on its repository. SQLite, MySQL, and MariaDB
expose their native upsert statement builders. Import `values_grid`,
`update_stmt` and `ExecutionOptions` from `papilio_db.sqlalchemy.repos` to
build custom queries. [PostgreSQL batch example](../README.md#save-your-first-order-with-postgresql)
· [Dialect-specific results](databases.md)

## Share a transaction across service calls

Bind a session with `transactions.use_session(db)` when calling atomic services
outside Dishka. A nested `atomic()` call shares the active explicit transaction.
Use `begin_nested()` for a savepoint when an individual write may fail and
the outer transaction should continue.

Save this as `settle_orders.py` beside the quickstart's `orders.py`. It prints
`1 True` after recovering from a duplicate-key error inside a savepoint.

```python
from asyncio import run

from orders import Order, Orders

from papilio_db.sqlalchemy import Engine, transactions
from papilio_db.tools.exceptions import ConflictExc


@transactions.atomic()
async def mark_paid(order_id: int) -> None:
    db = transactions.current_session()
    await Orders(db).update_by_id(order_id, Order(paid=True))


async def main() -> None:
    async with Engine("sqlite+aiosqlite://") as engine:
        async with engine.native.begin() as connection:
            await connection.run_sync(Order.metadata.create_all)

        async with engine.session() as db:
            with transactions.use_session(db):
                async with transactions.atomic():
                    orders = Orders(db)
                    order = await orders.create(Order(id=1, paid=False))
                    await mark_paid(order.id)

                    try:
                        async with transactions.begin_nested():
                            await orders.create(Order(id=1, paid=False))
                    except ConflictExc:
                        pass

        async with engine.session() as db:
            saved = await Orders(db).get_by_id(1)
            assert saved is not None
            print(saved.id, saved.paid)


if __name__ == "__main__":
    run(main())
```

Catch a recoverable database error outside its savepoint so rollback happens
first. Catch errors from a transaction outside its entire block when the
database can report failure during commit. Let an atomic block open its
transaction before doing work on that session. Ordinary SQLAlchemy queries
can automatically begin an implicit transaction.

## Inject a session with Dishka

Install `papilio-db[sqlalchemy-dishka]` and `aiosqlite`. The
`EngineProvider` supplies the managed engine and session factory at
application scope and an async session at request scope. A `SessionHandler`
receives its container through Dishka. Its `@session` methods resolve marked
dependencies and bind the session for atomic calls.

Save this as `check_database.py`. It prints `primary True`.

```python
from asyncio import run

from papilio_db.sqlalchemy import AsyncSession
from papilio_db.sqlalchemy.dishka import (
    EngineProvider,
    FromDishka,
    Provider,
    Scope,
    SessionHandler,
    make_async_container,
    session,
)


class DatabaseCheck(SessionHandler):
    @session
    async def run(self, label: str, db: FromDishka[AsyncSession]) -> str:
        alive = await db.ping()
        return f"{label} {alive}"


async def main() -> None:
    services = Provider()
    services.provide(DatabaseCheck, scope=Scope.APP)
    app = make_async_container(EngineProvider("sqlite+aiosqlite://"), services)
    try:
        check = await app.get(DatabaseCheck)
        print(await check.run("primary"))
    finally:
        await app.close()


if __name__ == "__main__":
    run(main())
```

Callers pass ordinary method arguments. Dishka supplies arguments annotated
with `FromDishka`. If a request scope is already active, decorated methods use
it. An application-scoped handler opens a request scope for each call when
it has no active request. Use `transactions.atomic()` inside the session
boundary when writes must commit together.

[Build and apply migrations](migrations.md) · [Discover feature models](discovery.md)
