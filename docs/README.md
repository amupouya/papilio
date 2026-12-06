# Papilio DB quickstart

For setup instructions and a portable repository example on all six dialects,
see [Connect to a database](databases.md).

Use Python 3.13 or later. From the repository checkout, create an environment
and install the development package with the SQLAlchemy extra and the SQLite driver.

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

## Integrations and extras

| Extra | Adds |
| --- | --- |
| `sqlalchemy` | Engines, pools, sessions, transactions, models, and repositories |
| `sqlalchemy-alembic` | [Alembic migrations with async drivers](migrations.md) |
| `sqlalchemy-dishka` | The SQLAlchemy integration and Dishka providers for injection |
| `sqlalchemy-geo` | The SQLAlchemy integration and GeoAlchemy2 spatial columns |
| `sqlalchemy-pgvector` | The SQLAlchemy integration and PostgreSQL pgvector columns |
| `tortoise` | A managed async Tortoise context and its native connection API |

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
