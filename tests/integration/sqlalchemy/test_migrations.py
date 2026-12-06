import sys
from argparse import Namespace
from asyncio import run
from io import StringIO
from os import getenv
from pathlib import Path
from uuid import uuid4

import pytest

from papilio_db.sqlalchemy import URL, Engine, make_url
from papilio_db.sqlalchemy.dialects import postgresql
from papilio_db.sqlalchemy.dialects.postgresql import geo, vector
from papilio_db.sqlalchemy.migrations import Config, command
from papilio_db.sqlalchemy.migrations._native import Connection
from papilio_db.sqlalchemy.orm import Mapped, Model, schema, types
from papilio_db.sqlalchemy.orm._native import inspect

_ENV = """\
from papilio_db.sqlalchemy.migrations import context, run_migrations

settings = context.config.attributes
run_migrations(
    settings["metadata"],
    url=settings.get("url"),
    version_table=settings["version_table"],
    include_name=settings["include_name"],
)
"""


def migration_config(
    tmp_path: Path,
    url: URL,
    metadata: schema.MetaData,
    *,
    extra_tables: tuple[str, ...] = (),
) -> Config:
    config_file = tmp_path / "alembic.ini"
    revisions = tmp_path / "migrations"
    command.init(Config(str(config_file)), str(revisions), template="async")
    config = Config(str(config_file))
    config.set_main_option("script_location", str(revisions))

    def include_name(name: str | None, kind: str, parents: object) -> bool:
        return kind != "table" or name in metadata.tables or name in extra_tables

    config.attributes.update(
        metadata=metadata,
        version_table=f"migration_version_{uuid4().hex[:8]}",
        include_name=include_name,
    )
    if url.get_backend_name() == "sqlite":
        config.set_main_option("sqlalchemy.url", str(url))
    else:
        config.attributes["url"] = url
    (revisions / "env.py").write_text(_ENV)
    return config


def migration_url(tmp_path: Path, backend: str) -> URL:
    if backend == "sqlite":
        return URL.create("sqlite+aiosqlite", database=str(tmp_path / "app.sqlite"))
    key = f"PAPILIO_TEST_{backend.upper()}_URL"
    value = getenv(key)
    if value is None:
        pytest.skip(f"Set {key} to run migrations on a disposable database.")
    return make_url(value)


@pytest.mark.parametrize(
    "backend", ["sqlite", "postgresql", "mysql", "mariadb", "mssql", "oracle"]
)
def test_migrations_use_native_alembic_commands(tmp_path: Path, backend: str) -> None:
    url = migration_url(tmp_path, backend)
    metadata = schema.MetaData()
    name = f"migration_items_{uuid4().hex[:8]}"
    child_name = f"{name}_ref"
    table = schema.Table(
        name,
        metadata,
        schema.Column("id", types.Integer(), primary_key=True, autoincrement=False),
    )
    config = migration_config(tmp_path, url, metadata, extra_tables=(child_name,))
    command.revision(config, message="initial", autogenerate=True, rev_id="0001")

    output = StringIO()
    config.output_buffer = output
    command.upgrade(config, "head", sql=True)
    assert f"CREATE TABLE {name}" in output.getvalue()

    command.upgrade(config, "head")

    async def insert_row() -> None:
        async with Engine(url) as engine, engine.native.begin() as conn:
            await conn.exec_driver_sql(f"INSERT INTO {name} (id) VALUES (9)")

    run(insert_row())

    config.attributes["metadata"] = updated = schema.MetaData()
    new_table = table.to_metadata(updated)
    new_table.append_column(
        schema.Column(
            "status", types.String(20), nullable=False, server_default="pending"
        )
    )
    child = schema.Table(
        child_name,
        updated,
        schema.Column("id", types.Integer(), primary_key=True, autoincrement=False),
        schema.Column("item_id", types.Integer(), nullable=False),
        schema.ForeignKeyConstraint(["item_id"], [f"{name}.id"], name=f"fk_{name}"),
    )
    schema.Index(f"ix_{name}", child.c.item_id)
    command.revision(config, message="add status", autogenerate=True, rev_id="0002")
    revision_path = next((tmp_path / "migrations/versions").glob("0002*.py"))
    revision = revision_path.read_text()
    assert "add_column" in revision and "status" in revision
    assert ("batch_alter_table" in revision) == (backend == "sqlite")
    assert "ForeignKeyConstraint" in revision and "create_index" in revision
    if backend == "mssql":
        assert "mssql_drop_default=True" in revision
    if backend in {"mysql", "mariadb"}:
        assert "drop_index" not in revision

    async def apply_on_existing_connection() -> None:
        async with Engine(url) as engine, engine.native.begin() as conn:

            def upgrade(connection: object) -> None:
                config.attributes["connection"] = connection
                try:
                    command.upgrade(config, "head")
                finally:
                    config.attributes.pop("connection")

            await conn.run_sync(upgrade)
            result = await conn.exec_driver_sql(f"SELECT id, status FROM {name}")
            assert result.one() == (9, "pending")

            def verify_constraints(connection: Connection) -> None:
                inspector = inspect(connection)
                assert any(
                    key["referred_table"] == name
                    and key["constrained_columns"] == ["item_id"]
                    for key in inspector.get_foreign_keys(child_name)
                )
                assert any(
                    index["column_names"] == ["item_id"]
                    for index in inspector.get_indexes(child_name)
                )

            await conn.run_sync(verify_constraints)

    run(apply_on_existing_connection())
    command.check(config)

    config.attributes["metadata"] = resized = schema.MetaData()
    final_table = new_table.to_metadata(resized)
    final_table.c.status.type = types.String(40)
    child.to_metadata(resized)
    command.revision(config, message="resize status", autogenerate=True, rev_id="0003")
    revision = next((tmp_path / "migrations/versions").glob("0003*.py")).read_text()
    assert "alter_column" in revision and "length=40" in revision
    command.upgrade(config, "head")
    command.check(config)

    command.downgrade(config, "0001")

    async def check_row_after_downgrade() -> None:
        async with Engine(url) as engine, engine.native.connect() as conn:
            result = await conn.exec_driver_sql(f"SELECT * FROM {name}")
            assert result.one() == (9,)

    run(check_row_after_downgrade())
    command.downgrade(config, "base")


def test_autogenerate_discovers_models_from_repeatable_flags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    package = tmp_path / f"models_{uuid4().hex}"
    package.mkdir()
    (package / "__init__.py").touch()
    source = """\
from papilio_db.sqlalchemy.orm import Model, col, schema

class Entry(Model):
    metadata = schema.MetaData()
    __tablename__ = {table!r}
    id = col.Int(primary_key=True)
"""
    orders = package / "orders.py"
    orders.write_text(source.format(table="discovery_orders"))
    (package / "payments.py").write_text(source.format(table="discovery_payments"))

    url = migration_url(tmp_path, "sqlite")
    config = migration_config(tmp_path, url, schema.MetaData())
    config.cmd_opts = Namespace(
        x=[f"models={orders}", f"models={package.name}.payments"]
    )
    (tmp_path / "migrations/env.py").write_text(
        "from papilio_db.sqlalchemy.migrations import run_migrations\n"
        "run_migrations()\n"
    )
    command.revision(config, message="discovered", autogenerate=True, rev_id="0001")
    revision = next((tmp_path / "migrations/versions").glob("0001*.py")).read_text()
    assert "create_table('discovery_orders'" in revision
    assert "create_table('discovery_payments'" in revision
    config.cmd_opts = None
    command.upgrade(config, "head")
    command.downgrade(config, "base")


@pytest.mark.parametrize("selection", ["cli", "env"])
def test_autogenerate_only_imports_the_selected_filename(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, selection: str
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    package = tmp_path / f"models_{uuid4().hex}"
    for domain in ("orders", "payments"):
        folder = package / domain
        folder.mkdir(parents=True)
        (folder / "db.py").write_text(f"""\
from papilio_db.sqlalchemy.orm import Model, col, schema

class Entry(Model):
    metadata = schema.MetaData()
    __tablename__ = 'discovery_{domain}'
    id = col.Int(primary_key=True)
""")
        (folder / "service.py").write_text(
            "raise AssertionError('unexpected import')\n"
        )

    url = migration_url(tmp_path, "sqlite")
    config = migration_config(tmp_path, url, schema.MetaData())
    env = tmp_path / "migrations/env.py"
    if selection == "cli":
        config.cmd_opts = Namespace(
            x=[
                f"models_path={package}",
                f"models_path={package / 'payments'}",
                "models_filename=db.py",
            ]
        )
        env.write_text(
            "from papilio_db.sqlalchemy.migrations import run_migrations\n"
            "run_migrations()\n"
        )
    else:
        env.write_text(f"""\
from papilio_db.tools.discovery import find_files, handle
from papilio_db.sqlalchemy.migrations import run_migrations

selected = find_files({str(package)!r}, filename='db.py')
run_migrations(discover=handle(selected))
""")

    command.revision(config, message="discovered", autogenerate=True, rev_id="0001")
    revision = next((tmp_path / "migrations/versions").glob("0001*.py")).read_text()
    assert "create_table('discovery_orders'" in revision
    assert "create_table('discovery_payments'" in revision
    config.cmd_opts = None
    command.upgrade(config, "head")
    command.downgrade(config, "base")


class VectorItem(Model):
    metadata = schema.MetaData()
    __tablename__ = "migration_vectors"

    id: Mapped[int] = postgresql.col.Int(primary_key=True, autoincrement=False)
    embedding = vector.Vector(3, info={"purpose": "search"})
    label = postgresql.col.CiText()
    attributes = postgresql.col.Array(postgresql.native.HSTORE())


class SpatialItem(Model):
    metadata = schema.MetaData()
    __tablename__ = "migration_spatial"

    id: Mapped[int] = postgresql.col.Int(primary_key=True, autoincrement=False)
    point = geo.Geometry("POINT", srid=4326)
    tile = geo.Raster(spatial_index=False)


_identity = schema.Sequence(
    "migration_item_ids", start=1000, minvalue=1000, maxvalue=9999
)


class PermutedItem(Model):
    metadata = schema.MetaData()
    __tablename__ = "migration_permuted"

    id: Mapped[int] = postgresql.col.PermutedInt(_identity, primary_key=True)


@pytest.mark.parametrize(
    ("case", "model", "extensions"),
    [
        ("vector", VectorItem, ("citext", "hstore", "vector")),
        ("postgis", SpatialItem, ("postgis", "postgis_raster")),
        ("permuteseq", PermutedItem, ("permuteseq",)),
    ],
)
def test_postgresql_prerequisites_are_generated_before_the_table(
    tmp_path: Path, case: str, model: type[Model], extensions: tuple[str, ...]
) -> None:
    url = migration_url(tmp_path, case)

    async def set_hstore(ddl: str) -> None:
        async with Engine(url) as engine, engine.native.begin() as conn:
            await conn.exec_driver_sql(ddl)

    if case == "vector":
        assert model.metadata.tables["migration_vectors"].c.embedding.info == {
            "purpose": "search"
        }
        run(set_hstore("CREATE EXTENSION IF NOT EXISTS hstore"))
    config = migration_config(
        tmp_path, url, model.metadata, extra_tables=("spatial_ref_sys",)
    )
    command.revision(config, message="initial", autogenerate=True, rev_id="0001")

    revision = next((tmp_path / "migrations/versions").glob("0001*.py")).read_text()
    table = revision.index("op.create_table")
    for extension in extensions:
        create = f'CREATE EXTENSION IF NOT EXISTS "{extension}"'
        assert revision.index(create) < table
    if case == "permuteseq":
        assert (
            revision.index("CREATE SEQUENCE IF NOT EXISTS migration_item_ids") < table
        )
    if case == "postgis":
        assert revision.index('"postgis"') < revision.index('"postgis_raster"')
    assert "DROP EXTENSION" not in revision

    if case == "vector":
        run(set_hstore("DROP EXTENSION hstore"))
    command.upgrade(config, "head")
    command.check(config)

    if case == "permuteseq":

        async def insert_with_generated_id() -> None:
            async with Engine(url) as engine, engine.native.begin() as conn:
                result = await conn.exec_driver_sql(
                    "INSERT INTO migration_permuted DEFAULT VALUES RETURNING id"
                )
                assert 1000 <= result.scalar_one() <= 9999

        run(insert_with_generated_id())

    command.downgrade(config, "base")

    async def check_extensions_after_downgrade() -> None:
        async with Engine(url) as engine, engine.native.connect() as conn:
            result = await conn.exec_driver_sql(
                "SELECT extname FROM pg_catalog.pg_extension"
            )
            assert set(extensions) <= set(result.scalars())

    run(check_extensions_after_downgrade())
