# Changelog

## 6.0.0.dev1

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
- Add an optional managed Tortoise context with native connections and shared
  discovery for model modules.
- Add optional Oxyde support for PostgreSQL, SQLite, and MySQL with managed
  named pools, native models and queries, transaction joining, and Dishka.
