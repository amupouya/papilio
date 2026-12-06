# Papilio DB documentation

Papilio DB gives async Python applications typed database models, native queries,
and explicit transaction boundaries. Each integration is independently installable.

| If you want to | Start here |
| --- | --- |
| Run your first query with SQLite | [Quickstart](#quickstart) |
| Connect to an existing database | [Drivers and URLs for all six SQLAlchemy dialects](databases.md) |
| Write a feature with SQLAlchemy | [Models, relationships, repositories, transactions, and Dishka](sqlalchemy.md) |
| Use Django-style model queries | [Tortoise models, QuerySets, and repositories](tortoise.md) |
| Try Oxyde's async ORM | [Typed models, named pools, native queries, and migrations](oxyde.md) |
| Change an existing schema | [SQLAlchemy migrations](migrations.md), [Tortoise migrations](tortoise.md#migrations-and-discovery), or [Oxyde migrations](oxyde.md#migrations-and-discovery) |
| Load models spread across features | [Model discovery](discovery.md) |
| Diagnose a connection or a failed write | [Connection probes and database exceptions](databases.md#check-a-session) |

| Integration | Database coverage | Query API |
| --- | --- | --- |
| SQLAlchemy | PostgreSQL, SQLite, MySQL, MariaDB, SQL Server, and Oracle | Native statements with an application-supplied async session |
| Tortoise | PostgreSQL, SQLite, MySQL, MariaDB, SQL Server, and Oracle | Native QuerySets with an application-owned context |
| Oxyde | PostgreSQL, SQLite, and MySQL | Native Query and model manager with a named pool |

## Quickstart

Use Python 3.13 or later. From the repository checkout, create an environment
and install the SQLAlchemy extra and the SQLite driver. The example uses an
in-memory SQLite database.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install '.[sqlalchemy]' aiosqlite
```

Save the following as `orders.py`.

```python
from asyncio import run

from papilio_db.sqlalchemy import Engine
from papilio_db.sqlalchemy.dialects import sqlite
from papilio_db.sqlalchemy.orm import Mapped, Model, col


class Order(Model):
    __tablename__ = "orders"

    id: Mapped[int] = col.Int(primary_key=True)
    paid: Mapped[bool] = col.Bool()


class Orders(sqlite.IdRepo[Order]):
    pass


async def main() -> None:
    async with Engine("sqlite+aiosqlite://") as engine:
        async with engine.native.begin() as connection:
            await connection.run_sync(Model.metadata.create_all)

        async with engine.session_factory.begin() as db:
            orders = Orders(db)
            created = await orders.create(Order(paid=False))
            await orders.update_by_id(created.id, Order(paid=True))
            order = await orders.get_by_id(created.id)
            assert order is not None
            print(order.id, order.paid)


if __name__ == "__main__":
    run(main())
```

Running `python orders.py` prints `1 True`. The async session context owns the
transaction and commits on successful exit.

1. `Engine` owns the connection pool and creates sessions from it. The outer
   context closes the engine when the application exits.
2. `Model` declares a table. The `id` and `paid` annotations describe the values
   read back as Python objects.
3. `Orders(db)` borrows the session. `sqlite.IdRepo` returns the inserted row,
   including its generated ID. `Order(paid=True)` supplies only the field to update.

Continue with the [SQLAlchemy guide](sqlalchemy.md) to share a transaction
across service calls or the [migrations guide](migrations.md) to store persistent
data across runs.

## Integrations and extras

| Extra | Adds |
| --- | --- |
| `sqlalchemy` | Engines, pools, sessions, transactions, models, and repositories |
| `sqlalchemy-alembic` | [Alembic migrations with async drivers](migrations.md) |
| `sqlalchemy-dishka` | The SQLAlchemy integration and Dishka providers for injection |
| `sqlalchemy-geo` | The SQLAlchemy integration and GeoAlchemy2 spatial columns |
| `sqlalchemy-pgvector` | The SQLAlchemy integration and PostgreSQL pgvector columns |
| `tortoise` | [Tortoise models, native queries, context, and repositories](tortoise.md) |
| `tortoise-dishka` | An application-scoped Tortoise context provider |
| `oxyde` | [Oxyde models, named pools, and native migrations](oxyde.md) |
| `oxyde-dishka` | An application-scoped Oxyde pool provider |

Dialect helpers live under `papilio_db.sqlalchemy.dialects` for PostgreSQL, SQLite,
MySQL, MariaDB, SQL Server, and Oracle. Choose the appropriate SQLAlchemy URL
and install its driver separately. The repository takes the application's session,
so several repositories can share the same transaction.

Column types use PascalCase in `col`, for example `col.Json`,
`postgresql.col.Jsonb`, and `mysql.col.VarChar`. When SQLAlchemy exposes both
a generic type and an exact SQL type with the same name, the SQL type has a
`Sql` prefix. For example, `col.Char` uses the portable string type and
`col.SqlChar` declares a SQL `CHAR` column.

[Connect to a database](databases.md) · [Database capabilities](../CAPABILITIES.md) · [Contributing](../CONTRIBUTING.md)

## Open a Tortoise context

Install the extra with `python -m pip install '.[tortoise]'` from the checkout.
Given Tortoise models in `db.py` files under `app/orders`, use the shared
discovery helper to select their module names. Open the context at the
application's resource boundary and use the native connection inside it.

```python
from asyncio import run

from papilio_db.tools.discovery import find_files
from papilio_db.tortoise.context import open_context


async def main() -> None:
    modules = find_files("app/orders", filename="db.py")
    async with open_context(
        db_url="sqlite://orders.db",
        modules={"orders": modules},
    ) as orm:
        client = orm.db()
        rows = await client.execute_query_dict("SELECT 1 AS alive")
        print(rows)


if __name__ == "__main__":
    run(main())
```

The app label is `orders`. Module names, loaded module objects, or a native
`TortoiseConfig` or configuration dictionary are supported. Each
`open_context()` call owns a fresh native context and closes its connections on
exit. Child tasks can use their inherited context while the owner is active.
Applications own schema changes and install drivers for non-SQLite databases
separately.

See the [Tortoise guide](tortoise.md) for typed models, repositories,
transactions, Dishka, migrations, and the six database backends.
