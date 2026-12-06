# Papilio DB capabilities

Papilio DB covers relational database access for modular Python applications.
SQLAlchemy is the first integration. Applications choose the backend, driver,
model fields, and transaction boundaries.

| Area | Available in the SQLAlchemy integration |
| --- | --- |
| Engines and pools | Create or reuse a native engine, configure pools, and dispose resources the application owns. |
| Sessions and transactions | Use native async sessions, shared atomic blocks, and explicit savepoints. |
| Models and schema | Declare typed common or dialect-specific columns, foreign keys, relationships, and loader options. |
| Statements and repositories | Run native statements, use model-based writes and typed reads, and compose single-row and batch operations through a caller-owned session. |
| Dialect helpers | Use database-specific column types and statement builders. PostgreSQL and SQLite repositories can return affected models. |
| Migrations | Use Alembic commands with async drivers and generate PostgreSQL extension prerequisites. [Migration guide](docs/migrations.md) |
| Optional integrations | Use Dishka providers, spatial columns, or PostgreSQL vector columns through the corresponding extra. |

Tortoise is available through an independent extra. Open a managed native
context, choose model modules with shared discovery, and use Tortoise's
connection API. [Tortoise quickstart](docs/README.md#open-a-tortoise-context)

[Installation and quickstart](docs/README.md)
