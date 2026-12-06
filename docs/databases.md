# Connect to a database

Each section installs the SQLAlchemy integration and an async driver from
PyPI. Set `PAPILIO_DB_URL` for the database you use, then run the
[shared repository example](#shared-repository-example). The container commands
start local databases with example credentials.

Allow a new server container to finish initializing before running the
shared example. The example creates tables and inserts order 1, so use a
fresh database when repeating it with a persistent target.

| Database | Async driver | Papilio dialect |
| --- | --- | --- |
| [SQLite](#sqlite) | `aiosqlite` | `sqlite` |
| [PostgreSQL](#postgresql) | `asyncpg` | `postgresql` |
| [MySQL](#mysql) | `asyncmy` | `mysql` |
| [MariaDB](#mariadb) | `asyncmy` | `mariadb` |
| [SQL Server](#sql-server) | `aioodbc` | `mssql` |
| [Oracle](#oracle) | `oracledb` | `oracle` |

The dialect modules are under `papilio_db.sqlalchemy.dialects`. Python 3.13 or
later is required. The driver examples use SQLAlchemy's native URL formats.
[SQLAlchemy dialects](https://docs.sqlalchemy.org/en/20/dialects/index.html)

## SQLite

SQLite runs in the Python process. Use this URL to open an in-memory database.

```bash
python -m pip install 'papilio-db[sqlalchemy]' aiosqlite
export PAPILIO_DB_URL='sqlite+aiosqlite://'
```

Use `sqlite+aiosqlite:///papilio.db` for a file. `sqlite.IdRepo` returns affected
models on writes with SQLite 3.35 or later. [SQLite quickstart](README.md) · [SQLite RETURNING](https://www.sqlite.org/lang_returning.html)

## PostgreSQL

```bash
python -m pip install 'papilio-db[sqlalchemy]' asyncpg
docker run --rm -d --name papilio-db-postgres \
  -e POSTGRES_USER=papilio -e POSTGRES_PASSWORD=papilio -e POSTGRES_DB=papilio \
  -p 127.0.0.1:55432:5432 postgres:17-bookworm
export PAPILIO_DB_URL='postgresql+asyncpg://papilio:papilio@127.0.0.1:55432/papilio'
```

`postgresql.IdRepo` returns affected models and provides batch upserts and
updates from a `VALUES` source. [PostgreSQL repository example](../README.md#save-your-first-order-with-postgresql)

## MySQL

```bash
python -m pip install 'papilio-db[sqlalchemy]' asyncmy
docker run --rm -d --name papilio-db-mysql \
  -e MYSQL_ROOT_PASSWORD=local-root -e MYSQL_DATABASE=papilio \
  -e MYSQL_USER=papilio -e MYSQL_PASSWORD=papilio \
  -p 127.0.0.1:53306:3306 mysql:8.4
export PAPILIO_DB_URL='mysql+asyncmy://papilio:papilio@127.0.0.1:53306/papilio'
```

Use the common `IdRepo` for model operations. `mysql.upsert` and
`mysql.upsert_many` build [`ON DUPLICATE KEY UPDATE` statements](https://dev.mysql.com/doc/refman/8.4/en/insert-on-duplicate.html).

## MariaDB

```bash
python -m pip install 'papilio-db[sqlalchemy]' asyncmy
docker run --rm -d --name papilio-db-mariadb \
  -e MARIADB_ROOT_PASSWORD=local-root -e MARIADB_DATABASE=papilio \
  -e MARIADB_USER=papilio -e MARIADB_PASSWORD=papilio \
  -p 127.0.0.1:53307:3306 mariadb:11.8
export PAPILIO_DB_URL='mariadb+asyncmy://papilio:papilio@127.0.0.1:53307/papilio'
```

Use `mariadb.upsert` or `mariadb.upsert_many` for native upserts. For native
statements, MariaDB 11.8 supports `RETURNING` on inserts and single-table deletes.
[MariaDB INSERT](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/inserting-loading-data/insert) · [MariaDB DELETE](https://mariadb.com/docs/server/reference/sql-statements/data-manipulation/changing-deleting-data/delete)

## SQL Server

Install [Microsoft ODBC Driver 18](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) on the machine that runs Python. Start SQL Server and wait for it to accept connections before creating the example database.

```bash
python -m pip install 'papilio-db[sqlalchemy]' aioodbc
docker run --rm -d --name papilio-db-sqlserver \
  -e ACCEPT_EULA=Y -e MSSQL_PID=Developer -e MSSQL_SA_PASSWORD='Papilio-Example1' \
  -p 127.0.0.1:51433:1433 mcr.microsoft.com/mssql/server:2022-latest
docker exec papilio-db-sqlserver /opt/mssql-tools18/bin/sqlcmd \
  -S localhost -U sa -P 'Papilio-Example1' -C -b -Q 'CREATE DATABASE papilio'
export PAPILIO_DB_URL='mssql+aioodbc://sa:Papilio-Example1@127.0.0.1:51433/papilio?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes'
```

SQLAlchemy compiles `.returning()` to SQL Server's `OUTPUT` clause. The URL above
trusts the local container's certificate. [SQLAlchemy SQL Server driver](https://docs.sqlalchemy.org/en/20/dialects/mssql.html#aioodbc) · [SQL Server OUTPUT](https://learn.microsoft.com/en-us/sql/t-sql/queries/output-clause-transact-sql)

## Oracle

Use the `oracledb` async driver in thin mode and connect to the pluggable database
service `FREEPDB1`. Wait for the container's health check before running the example.

```bash
python -m pip install 'papilio-db[sqlalchemy]' oracledb
docker run --rm -d --name papilio-db-oracle \
  -e ORACLE_PASSWORD='Papilio-Example1' \
  -e APP_USER=papilio -e APP_USER_PASSWORD='Papilio-Example1' \
  -p 127.0.0.1:51521:1521 gvenzl/oracle-free:23-slim-faststart
docker exec papilio-db-oracle healthcheck.sh
export PAPILIO_DB_URL='oracle+oracledb://papilio:Papilio-Example1@127.0.0.1:51521?service_name=FREEPDB1'
```

SQLAlchemy maps `.returning()` to Oracle's `RETURNING INTO` syntax. [SQLAlchemy Oracle driver](https://docs.sqlalchemy.org/en/20/dialects/oracle.html#python-oracledb)

## Shared repository example

Save this as `portable_orders.py` and run it against a fresh database configured
above. The application supplies the same session for create, update, and read.

```python
from asyncio import run
from os import environ

from papilio_db.sqlalchemy import Engine
from papilio_db.sqlalchemy.orm import Mapped, Model, col
from papilio_db.sqlalchemy.repos import IdRepo


class Order(Model):
    __tablename__ = "papilio_orders"

    id: Mapped[int] = col.Int(primary_key=True, autoincrement=False)
    paid: Mapped[bool] = col.Bool()


class Orders(IdRepo[Order]):
    pass


async def main() -> None:
    async with Engine(environ["PAPILIO_DB_URL"]) as engine:
        async with engine.native.begin() as conn:
            await conn.run_sync(Model.metadata.create_all)

        async with engine.session_factory.begin() as db:
            orders = Orders(db)
            await orders.create(Order(id=1, paid=False))
            await orders.update_by_id(1, Order(paid=True))
            order = await orders.get_by_id(1)
            assert order is not None
            print(order.id, order.paid)


if __name__ == "__main__":
    run(main())
```

```console
$ python portable_orders.py
1 True
```

## Check a session

Use the async driver URL for your database. The session factory and the
Dishka provider both supply an `AsyncSession` with these helpers.

```python
from asyncio import run
from os import environ

from papilio_db.sqlalchemy import Engine


async def main() -> None:
    async with Engine(environ["PAPILIO_DB_URL"]) as engine:
        async with engine.session() as db:
            print(await db.ping())
            print(await db.now())


if __name__ == "__main__":
    run(main())
```

`ping()` returns `True` when the database answers and raises the applicable
error if the query fails. `now()` returns the database's `CURRENT_TIMESTAMP`
as a `datetime`. Both use the current session and follow its native transaction
behavior. Choose an async driver and `open_async_engine()` when you only need
native connections. To use the helpers with a factory you construct yourself,
pass `class_=AsyncSession` to `async_sessionmaker()`.

## Handle database errors

Engines opened by Papilio from a URL translate database errors for native
connections, sessions, and repositories. The transaction context rolls back
when a write raises. For example, after the shared example inserts order 1,
a second insert with that ID raises `ConflictExc`.

```python
from papilio_db.sqlalchemy import insert
from papilio_db.tools.exceptions import ConflictExc

try:
    async with engine.session_factory.begin() as db:
        stmt = insert(Order).values(id=1, paid=False)
        await db.execute(stmt)
except ConflictExc as error:
    print(error.dialect, error.native_code, error.constraint, error.columns)
```

The same handler works around repository calls and catches deferred conflicts
that surface at commit. A diagnostic field is `None` when its value is unknown.
The public message excludes SQL and parameter values. The driver's exception
is preserved as the cause for debugging.

For an async engine you create and own, call `enable_exceptions(engine)` once
from `papilio_db.sqlalchemy.repos`. The same module exports `handle_errors()`,
a context manager that translates SQLAlchemy pool checkout timeouts,
unsupported compilation, and result cardinality errors at the call site.

| If the caller needs to handle | Catch |
| --- | --- |
| A duplicate or conflicting key | `ConflictExc` |
| A related row that violates a foreign key | `ForeignKeyExc` |
| A null or check-constraint violation | `NotNullExc` or `CheckExc` |
| A missing or ambiguous single-row result | `NoResultExc` or `MultipleResultsExc` |
| A failed connection or exhausted pool wait | `ConnectionExc` or `PoolTimeoutExc` |
| A deadlock or serialization failure | `DeadlockExc` or `SerializationExc` |

These types live in `papilio_db.tools.exceptions`. The available diagnostics
depend on the driver and operation. Tortoise and Oxyde use explicit error
boundaries around native operations. [Tortoise errors](tortoise.md#optional-dependency-injection-and-errors)
· [Oxyde errors](oxyde.md#errors-and-write-results)

Import shared query helpers such as `values_grid` and `ExecutionOptions`
from `papilio_db.sqlalchemy.repos`. [Choose a SQLAlchemy repository](sqlalchemy.md#choose-a-repository-and-result-contract)
