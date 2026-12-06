# SQLAlchemy migrations

Use Alembic to generate versioned schema changes, review the SQL, and apply
the revisions to your application's database.

## Create your first migration

Install the migrations extra from a Papilio DB checkout and install the
async driver. This walkthrough uses SQLite and the `orders.py` model from
the [quickstart](README.md#quickstart). Run the initialization command in
your application's directory with `orders.py` beside `alembic.ini`.

```sh
python -m pip install '.[sqlalchemy-alembic]' aiosqlite
papilio-alembic init -t async migrations
```

`papilio-alembic` uses Alembic's CLI. The generated revision directory and
`alembic.ini` belong to your application. In `migrations/env.py`, use the
metadata that contains the application's imported models.

```python
from os import environ

from orders import Order
from papilio_db.sqlalchemy.migrations import run_migrations

run_migrations(Order.metadata, url=environ["DATABASE_URL"])
```

Use the application's async URL. You can also set `sqlalchemy.url` in
`alembic.ini` and omit the `url` argument.

```sh
export DATABASE_URL='sqlite+aiosqlite:///orders.db'
papilio-alembic revision --autogenerate -m "create orders"
papilio-alembic upgrade head --sql
papilio-alembic upgrade head
papilio-alembic check
papilio-alembic current
```

The first revision creates the `orders` table in `orders.db`. `check` compares
model metadata with the current schema. `current` shows the revision recorded
by the target database. Commit the reviewed revision with the model changes.

## Add a column with existing data

Save this as `seed_orders.py` and run it once after the first upgrade.

```python
from asyncio import run
from os import environ

from orders import Order

from papilio_db.sqlalchemy import Engine, insert


async def main() -> None:
    async with Engine(environ["DATABASE_URL"]) as engine:
        async with engine.session_factory.begin() as db:
            await db.execute(insert(Order).values(id=1, paid=False))


if __name__ == "__main__":
    run(main())
```

Add a nullable field to `Order` and leave the existing fields as they are.

```python
memo: Mapped[str | None] = col.VarChar(80, nullable=True)
```

```sh
papilio-alembic revision --autogenerate -m "add order memo"
papilio-alembic upgrade head
papilio-alembic check
```

Save the following as `verify_order.py`. After the upgrade,
`python verify_order.py` prints `1 False None`. This checks the existing row
and its newly added field.

```python
from asyncio import run
from os import environ

from orders import Order

from papilio_db.sqlalchemy import Engine


async def main() -> None:
    async with Engine(environ["DATABASE_URL"]) as engine:
        async with engine.session() as db:
            order = await db.get(Order, 1)
            assert order is not None
            print(order.id, order.paid, order.memo)


if __name__ == "__main__":
    run(main())
```

On the disposable database, run `papilio-alembic downgrade -1` to remove the
column, then `papilio-alembic current` to confirm that the first revision is
the active one. Restore `orders.py` and the read query to match that revision
before running the application against the downgraded schema. Test upgrades
and downgrades on disposable copies with representative data before deployment.

Review generated revisions before applying them. Revision history, branches,
merges, and manual operations use Alembic's original commands and format.
`run_migrations()` forwards options such as `include_schemas`, `include_object`
and `compare_type` to Alembic.

| Database | Generated revisions |
| --- | --- |
| PostgreSQL | Adds extension and sequence prerequisites for dependent schema changes. |
| SQLite | Uses batch operations. Offline SQL for batches that need reflection requires Alembic's `copy_from` table definition. |
| MySQL and MariaDB | Drop a table together with its indexes, including indexes used by foreign keys. |
| SQL Server | Drops a column's default constraint using Alembic's `mssql_drop_default` option before dropping that column. |
| Oracle | Uses Alembic's native Oracle operations and revision format. |

Alembic requires explicit operations for table and column renames. Review
destructive changes and write application-specific data migrations in the revision.

For programmatic use, import `Config`, `command`, `op`, `Operations`,
`BatchOperations`, `EnvironmentContext`, `MigrationContext` and
`ScriptDirectory` from `papilio_db.sqlalchemy.migrations`. Run commands from a
synchronous entry point, or use Alembic's connection-sharing pattern with
`AsyncConnection.run_sync()` inside an existing event loop.

## Discover models

Choose a Python module, package, `.py` file, or directory that contains models.
Files and directories use the application's Python import path, so relative
imports inside model packages work as they do during normal application imports.

Use [the discovery guide](discovery.md) to choose one file, a directory,
or matching filenames across features.

In `env.py`, choose the model sources to load by default.

```python
from papilio_db.sqlalchemy.migrations import run_migrations
from papilio_db.tools.discovery import find_files, handle

selected = find_files("app", filename="db.py")
run_migrations(discover=handle(selected))
```

To select sources on the command line, call `run_migrations()` in `env.py` and
pass Alembic's `-x` arguments before the command. Use `models_path` with
`models_filename` to select exact matches recursively. Repeat `models_path`
for multiple directories. A `models_path` without a filename selects all Python
files in that tree. Use `models` for a single file or a dotted module name.

```sh
papilio-alembic -x models_path=./app -x models_filename=db.py \
  revision --autogenerate -m "create models"
papilio-alembic upgrade head
```

An application can use discovery without Alembic. Use `discover_models()` for
the mapped classes and `discover_metadata()` for their distinct native metadata
collections. Explicit metadata can also be passed with discovery enabled.

```python
from pathlib import Path

from papilio_db.sqlalchemy.orm import discover_metadata, discover_models
from papilio_db.tools.discovery import find_files, from_file, handle

billing = from_file(Path("app/billing/models.py"))
features = find_files("app/features", filename="db.py")
modules = handle(billing, features)
models = discover_models(*modules)
metadata = discover_metadata(*modules)
```

## PostgreSQL extensions

Autogenerate places `CREATE EXTENSION IF NOT EXISTS` for `citext`, `hstore`,
`vector`, `postgis`, `postgis_raster` and `permuteseq` before dependent schema
operations. For `PermutedInt`, it also provisions the supplied sequence. The
same generated revision can provision a clean target when the autogenerate
database already has the prerequisites. The extension files and privileges
must be available on the target PostgreSQL server.

Extension-owned tables are excluded from schema diffs. Generated downgrades
retain shared extensions and sequences. Declare other extensions explicitly
in a revision with `CreateExtension`.

```python
from papilio_db.sqlalchemy.dialects.postgresql.ext import CreateExtension
from papilio_db.sqlalchemy.migrations import op


def upgrade() -> None:
    op.execute(CreateExtension("vector"))
```

## Run the migration integration tests

SQLite runs locally. To test another dialect, set
`PAPILIO_TEST_POSTGRESQL_URL`, `PAPILIO_TEST_MYSQL_URL`,
`PAPILIO_TEST_MARIADB_URL`, `PAPILIO_TEST_MSSQL_URL` or
`PAPILIO_TEST_ORACLE_URL` to an async URL for a disposable database.
Use a fresh PostgreSQL database with the server extension available for
`PAPILIO_TEST_VECTOR_URL`, `PAPILIO_TEST_POSTGIS_URL` and
`PAPILIO_TEST_PERMUTESEQ_URL`.

The engine tests execute their generated revisions, including column changes,
foreign keys, indexes, upgrades, and downgrades with existing rows.

```sh
python -m pytest tests/integration/sqlalchemy/test_migrations.py
```
