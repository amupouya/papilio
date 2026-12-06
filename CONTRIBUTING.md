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

Oxyde tests run against an isolated SQLite file by default. To include
PostgreSQL and MySQL, point the test suite at disposable databases.

```sh
export PAPILIO_TEST_OXYDE_POSTGRESQL_URL='postgresql://user:password@localhost/papilio_test'
export PAPILIO_TEST_OXYDE_MYSQL_URL='mysql://user:password@localhost/papilio_test'
python -m pytest tests/integration/oxyde
```

The package version comes from `pyproject.toml`. When it changes, update both
READMEs and the changelog.

## Release a verified tag

The [CI workflow](.github/workflows/ci.yml) builds the wheel and source
distribution once. It checks the base package, each extra on its own, and
the combined installation outside the checkout. PostgreSQL and MySQL run as
live services for the Oxyde suite. The SQLAlchemy and Tortoise live matrices
run on tags and when **Run every live database job** is selected in CI.

1. Prepare the approved version in `pyproject.toml`, both READMEs, and
   `CHANGELOG.md`. Push and verify the release commit, then push its matching
   version tag. Tag CI checks the changelog packaged in the source distribution
   and runs the full live matrices against the wheel built in the same run.
2. Before the first upload, create the `pypi` GitHub environment and configure
   a pending PyPI Trusted Publisher for project `papilio-db`, owner
   `amupouya`, repository `papilio-db`, workflow `ci.yml`, and environment
   `pypi`. [PyPI setup](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
3. Configure `TELEGRAM_CHANNEL` as `@papilio_framework` and set
   `TELEGRAM_BOT_TOKEN` for Papilio Relay. If an announcement project
   map is configured in `PAPILIO_RELAY_PROJECTS`, include
   `amupouya/papilio-db` in it.
4. After tag CI passes, select that tag in **Actions → CI → Run workflow**
   and enable **Publish**. The workflow verifies the distributions, uploads
   them to PyPI, creates the GitHub release, then announces it on Telegram.
5. Install the published package from PyPI in a fresh environment and run
   the [quickstart](docs/README.md).

If GitHub Releases or Telegram fails after the PyPI upload, rerun the failed
jobs in that workflow run so they reuse the verified artifacts.
