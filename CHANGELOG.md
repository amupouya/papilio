# Changelog

## 6.0.2

- Expose native SQLAlchemy engine, mapped-column, and Alembic options to type checkers, while preserving driver- and dialect-specific keywords.

## 6.0.1

- Accept an imported Python package in `papilio_db.tools.discovery.from_path()`.
  Package discovery uses Python's native package walker and includes the
  package itself.

## 6.0.0

This is the first standalone release of Papilio DB. Install `papilio-db`
with your integration extra and import it as `papilio_db`.

- Package the relational database integration independently as `papilio-db`,
  with typed public imports under `papilio_db`.
- Include SQLAlchemy engines, sessions, transactions, typed models and
  relationships, and repository helpers, with optional Dishka, spatial,
  and PostgreSQL vector integrations.
- Use PascalCase for common and dialect column types, including `Json`,
  `Jsonb`, and `VarChar`. Use a `Sql` prefix for exact SQL types that share
  a name with a generic column helper, such as `SqlChar` and `SqlUuid`.
- Add async Alembic migrations with the `papilio-alembic` command and optional
  SQLAlchemy model discovery from Python modules, packages, files, or directories.
- Add Tortoise models, native queries, repositories, transactions, migrations,
  and optional Dishka on six database engines.
- Add experimental Oxyde support for PostgreSQL, SQLite, and MySQL with named
  pools, native models and queries, transaction joining, and Dishka. See
  the [guide](https://github.com/amupouya/papilio-db/blob/v6.0.0/docs/oxyde.md)
  for known upstream write and migration limitations.
- Add a learning guide, executable examples, and live database checks for
  tagged releases.
