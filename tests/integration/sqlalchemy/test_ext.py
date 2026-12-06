from asyncio import run
from typing import assert_type

from papilio_db.sqlalchemy import Engine, select
from papilio_db.sqlalchemy.dialects import (
    mssql,
    mysql,
    oracle,
    postgresql,
    sqlite,
)
from papilio_db.sqlalchemy.dialects.mariadb import geo as maria_geo
from papilio_db.sqlalchemy.dialects.mssql import geo as sqlserver_geo
from papilio_db.sqlalchemy.dialects.mysql import geo as mysql_geo
from papilio_db.sqlalchemy.dialects.oracle import vector as ora_vector
from papilio_db.sqlalchemy.dialects.postgresql import ext, geo, vector
from papilio_db.sqlalchemy.dialects.sqlite import geo as sqlite_geo
from papilio_db.sqlalchemy.dialects.sqlite import json
from papilio_db.sqlalchemy.orm import Mapped, Model, col, schema


def test_permuted_column_uses_the_caller_sequence() -> None:
    sequence = schema.Sequence("Order's ID", schema="billing")

    class Order(Model):
        metadata = schema.MetaData()
        __tablename__ = "ext_orders"
        id: Mapped[int] = postgresql.col.PermutedInt(
            sequence, primary_key=True, permutation_key=7
        )

    table = Order.__table__
    assert isinstance(table, schema.Table)
    statement = schema.CreateTable(table)
    compiled = str(statement.compile(dialect=postgresql.native.dialect()))
    assert "id BIGINT" in compiled
    assert (
        """permute_nextval(CAST('billing."Order''s ID"' AS REGCLASS), 7)""" in compiled
    )
    assert_type(Order().id, int)


def test_extension_creation_quotes_identifiers() -> None:
    statement = ext.CreateExtension("postgis", schema='ext"space')
    dialect = postgresql.native.dialect()
    assert str(statement.compile(dialect=dialect)) == (
        'CREATE EXTENSION IF NOT EXISTS "postgis" WITH SCHEMA "ext""space"'
    )


def test_spatial_and_vector_types_compile_in_their_dialects() -> None:
    geometry = geo.Geometry("POINT", srid=4326)
    assert_type(geometry, Mapped[geo.WKBElement])
    assert mysql_geo.Geometry is geo.Geometry
    assert maria_geo.Geometry is geo.Geometry
    assert sqlite_geo.Geometry is geo.Geometry
    assert sqlserver_geo.Geometry is geo.Geometry

    class Place(Model):
        metadata = schema.MetaData()
        __tablename__ = "ext_places"
        id: Mapped[int] = col.BigInt(primary_key=True)
        point = geometry

    table = Place.__table__
    assert isinstance(table, schema.Table)
    ddl = schema.CreateTable(table)
    assert "geometry(POINT,4326)" in str(
        ddl.compile(dialect=postgresql.native.dialect())
    )
    assert "geometry" in str(ddl.compile(dialect=sqlite.native.dialect())).lower()
    assert "POINT" in str(ddl.compile(dialect=mysql.native.dialect()))
    assert "geometry" in str(ddl.compile(dialect=mssql.native.dialect())).lower()
    assert (
        vector.native.VECTOR(3).compile(dialect=postgresql.native.dialect())
        == "VECTOR(3)"
    )

    class Item(Model):
        metadata = schema.MetaData()
        __tablename__ = "ext_oracle_items"
        id = col.Int(primary_key=True)
        embedding = ora_vector.Vector(dim=3)

    distance = ora_vector.distance(Item.embedding, "[1,2,3]", ora_vector.Metric.COSINE)
    statement = select(distance)
    sql = str(statement.compile(dialect=oracle.native.dialect()))
    assert "vector_distance(ext_oracle_items.embedding, :" in sql
    assert ", COSINE)" in sql


def test_sqlite_json_each_and_tree_return_native_rows() -> None:
    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine:
            async with engine.session() as db:
                children = json.each('{"items":[1,2]}', "$.items")
                result = await db.scalars(
                    select(children.c.value).order_by(children.c.key)
                )
                assert result.all() == [1, 2]
                nodes = json.tree('{"items":[1,2]}')
                statement = select(nodes.c.fullkey).where(nodes.c.atom == 2)
                assert await db.scalar(statement) == "$.items[1]"

    run(exercise())
