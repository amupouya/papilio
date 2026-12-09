<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-db/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-db/main/assets/logo-light.webp" width="540" alt="Papilio DB">
  </picture>
  <h1>Papilio DB</h1>
  <p>Typed relational database tools for modular Python applications, with repositories, sessions, and native dialects.</p>
  <p>Powered by <a href="https://www.sqlalchemy.org/">SQLAlchemy</a>, with optional <a href="https://dishka.readthedocs.io/">Dishka</a> integration.</p>
  <p>
    <a href="https://github.com/amupouya/papilio-db/blob/main/CHANGELOG.md"><img alt="Repository version 6.0.2" src="https://img.shields.io/badge/version-6.0.2-008E77"></a>
    <a href="https://pypi.org/project/papilio-db/"><img alt="Published version on PyPI" src="https://img.shields.io/pypi/v/papilio-db?color=008E77"></a>
    <a href="https://github.com/amupouya/papilio-db/actions/workflows/ci.yml"><img alt="CI status on main" src="https://github.com/amupouya/papilio-db/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="Papilio Telegram channel" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-db/"><img alt="Python 3.13–3.14" src="https://img.shields.io/badge/Python-3.13%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-db/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-db/blob/main/docs/README.md">Documentation</a> ·
    <a href="https://github.com/amupouya/papilio-db/releases">Releases</a> ·
    <a href="https://github.com/amupouya/papilio-db/blob/main/CHANGELOG.md">Changelog</a> ·
    <a href="https://github.com/amupouya/papilio-db/blob/main/README.fa.md">فارسی</a>
  </p>
</div>

Define models and repositories in the feature modules that own them. Open the engine at the application boundary and pass the same session to repositories that share a transaction.

[Start learning Papilio DB](https://github.com/amupouya/papilio-db/blob/main/docs/README.md) · [Build a feature with SQLAlchemy](https://github.com/amupouya/papilio-db/blob/main/docs/sqlalchemy.md) · [Manage schema changes](https://github.com/amupouya/papilio-db/blob/main/docs/migrations.md)

## What you can build

| Integration | What you can build |
| --- | --- |
| [**SQLite**](#run-your-first-query-with-sqlite) | Define typed models and relationships, execute native statements, and return models from repository writes. |
| [**PostgreSQL**](#save-your-first-order-with-postgresql) | Share atomic transactions across repositories, upsert batches, and use PostgreSQL types and query helpers. |
| [**MySQL**][mysql] | Use typed models, MySQL columns, and `ON DUPLICATE KEY UPDATE` helpers. |
| [**MariaDB**][mariadb] | Use the same repository API with MariaDB's native statements and upserts. |
| [**SQL Server**][mssql] | Connect through an async ODBC driver and use SQL Server types and native `OUTPUT` clauses. |
| [**Oracle**][oracle] | Connect with the async thin driver, use Oracle types, and retrieve values with native `RETURNING INTO`. |
| [**Dishka**][extras] | Inject the engine and scoped database sessions into application services. |

## Run your first query with SQLite

Install the SQLAlchemy extra and the SQLite driver in a Python 3.13 or 3.14 environment. The example uses an in-memory database.

```bash
python -m pip install 'papilio-db[sqlalchemy]' aiosqlite
```

Save this as `local_orders.py`.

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

```console
$ python local_orders.py
1 True
```

[Quickstart][quickstart] · [Typed models and relationships][capabilities] · [Optional integrations][extras]

## Save your first order with PostgreSQL

The example uses a PostgreSQL repository to upsert a batch and update one order in the same transaction. Install the SQLAlchemy extra and the PostgreSQL driver.

```bash
python -m pip install 'papilio-db[sqlalchemy]' asyncpg
```

Start a local PostgreSQL instance and wait for it to be ready. If you already have one, set `PAPILIO_DB_URL` to its asyncpg URL.

```bash
docker run --rm -d --name papilio-db-postgres \
  -e POSTGRES_USER=papilio -e POSTGRES_PASSWORD=papilio -e POSTGRES_DB=papilio \
  -p 127.0.0.1:55432:5432 postgres:17-bookworm
```

Save this as `pg_orders.py`.

```python
from asyncio import run
from os import getenv

from papilio_db.sqlalchemy import Engine, transactions
from papilio_db.sqlalchemy.dialects import postgresql
from papilio_db.sqlalchemy.orm import Mapped, Model, col


class Order(Model):
    __tablename__ = "orders"

    id: Mapped[int] = col.Int(primary_key=True)
    paid: Mapped[bool] = col.Bool()


class Orders(postgresql.IdRepo[Order]):
    pass


async def main() -> None:
    url = getenv(
        "PAPILIO_DB_URL",
        "postgresql+asyncpg://papilio:papilio@127.0.0.1:55432/papilio",
    )
    async with Engine(url) as engine:
        async with engine.native.begin() as connection:
            await connection.run_sync(Model.metadata.create_all)

        async with engine.session() as db:
            orders = Orders(db)
            with transactions.use_session(db):
                async with transactions.atomic():
                    await orders.upsert_many(
                        [Order(id=42, paid=False), Order(id=43, paid=True)],
                        keys=[Order.id],
                        update=[Order.paid],
                    )
                    order = await orders.update_by_id(42, Order(paid=True))
                    assert order is not None
                    print(f"Order {order.id}: paid={order.paid}")


if __name__ == "__main__":
    run(main())
```

```console
$ python pg_orders.py
Order 42: paid=True
```

[Configure your integration][extras] · [Share sessions and transactions][capabilities]

## Choose a database

Papilio DB ships dialect helpers for [PostgreSQL][postgresql], [SQLite][sqlite], [MySQL][mysql], [MariaDB][mariadb], [SQL Server][mssql], and [Oracle][oracle]. Each guide covers driver installation, a connection URL, and a [shared repository example][portable]. [Optional integrations][extras] · [Database capabilities][capabilities]

[Tortoise](https://github.com/amupouya/papilio-db/blob/main/docs/tortoise.md) and the experimental [Oxyde integration](https://github.com/amupouya/papilio-db/blob/main/docs/oxyde.md) are independently installable.

## Papilio ecosystem

| Project | Use it for |
| --- | --- |
| [Papilio API](https://github.com/amupouya/papilio-api) | HTTP APIs, controllers, validation, and responses for FastAPI and Litestar. |
| [Papilio Tasks](https://github.com/amupouya/papilio-tasks) | Background jobs, scheduled work, and event consumers. |
| [Papilio Tools](https://github.com/amupouya/papilio-tools) | File I/O, settings, localization, and caching. |

[Release announcements on Telegram](https://t.me/papilio_framework)

## License

Papilio DB is distributed under the [MIT License][license].

[Changelog][changelog] · [Contributing][contributing] · [Report an issue][issues]

[quickstart]: https://github.com/amupouya/papilio-db/blob/main/docs/README.md
[extras]: https://github.com/amupouya/papilio-db/blob/main/docs/README.md#integrations-and-extras
[postgresql]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#postgresql
[sqlite]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#sqlite
[mysql]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#mysql
[mariadb]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#mariadb
[mssql]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#sql-server
[oracle]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#oracle
[portable]: https://github.com/amupouya/papilio-db/blob/main/docs/databases.md#shared-repository-example
[capabilities]: https://github.com/amupouya/papilio-db/blob/main/CAPABILITIES.md
[changelog]: https://github.com/amupouya/papilio-db/blob/main/CHANGELOG.md
[contributing]: https://github.com/amupouya/papilio-db/blob/main/CONTRIBUTING.md
[issues]: https://github.com/amupouya/papilio-db/issues
[license]: https://github.com/amupouya/papilio-db/blob/main/LICENSE
