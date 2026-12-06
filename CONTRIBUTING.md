# Contributing to Papilio DB

Pick a capability and agree on the caller, public imports, resource ownership
and acceptance checks before implementing it. The [capability inventory](CAPABILITIES.md)
lists the scope of the rebuild.

Use a virtual environment with Python 3.13 or later and pip 25.1 or later.

```sh
python -m pip install --group dev -e .
python -m ruff check .
python -m ruff format --check .
python -m pyright
python -m pytest
```

Match test paths to the capability under test. Use `tests/unit` for isolated
behavior, `tests/integration` for real services and resources, and
`tests/packaging` for distributions and public imports. Include `__init__.py`
in test packages. Document each capability when its public example passes from
an installed wheel.

## Build and check the package

Run the distribution checks from the repository root.

```sh
python -m build
python -m twine check --strict dist/*
```

The [CI workflow](.github/workflows/ci.yml) tests the installed wheel on
Python 3.13 and 3.14. Packaging tests check public imports and the typing marker
in an isolated process.

Run the [SQLAlchemy live migrations workflow](.github/workflows/sqlalchemy-live.yml)
manually to exercise generated revisions on the six database engines and the
pgvector, PostGIS, and permuteseq PostgreSQL images. The same runner works
locally with Docker and the database's async driver installed.

```sh
python -m pip install '.[sqlalchemy-alembic,sqlalchemy-geo,sqlalchemy-pgvector]' pytest asyncpg
bash tests/integration/sqlalchemy/run_live_migrations.sh postgresql
```

The runner starts and removes its own container. For `mssql`, install the
Microsoft ODBC Driver 18 and `aioodbc` on the host. For `permuteseq`, the
runner builds the extension image from the pinned PGXN archive.

Run the [Tortoise live workflow](.github/workflows/tortoise-live.yml) for the
six native Tortoise backends. Its local runner uses a disposable database for
each invocation.

```sh
python -m pip install '.[tortoise-dishka]' pytest asyncpg
bash tests/integration/tortoise/run_live.sh postgresql
```

Install `asyncmy` for MySQL or MariaDB, or `asyncodbc` and the matching system
ODBC driver for SQL Server and Oracle. Set `TORTOISE_ORACLE_ODBC_DRIVER` to the
registered Oracle driver name. The SQL Server runner defaults to Microsoft
ODBC Driver 18.

The package version comes from `pyproject.toml`. When it changes, update both
READMEs and the changelog.
