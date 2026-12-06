from asyncio import run
from datetime import UTC, datetime
from types import ModuleType
from typing import assert_type, cast
from uuid import UUID, uuid4

import pytest
from sqlalchemy.orm import DeclarativeBase

from papilio_db.sqlalchemy import Engine, insert, select, update
from papilio_db.sqlalchemy.dialects import (
    mariadb,
    mssql,
    mysql,
    oracle,
    postgresql,
    sqlite,
)
from papilio_db.sqlalchemy.orm import (
    JSONValue,
    Mapped,
    Model,
    col,
    schema,
    types,
)


class Tracked(Model):
    __abstract__ = True

    occurred_at: Mapped[datetime] = col.DateTime(timezone=True)


class Order(Tracked):
    __tablename__ = "orm_orders"

    number: Mapped[str] = col.Char(length=32, primary_key=True)
    paid: Mapped[bool] = col.Bool(default=False)
    verified = col.Bool(nullable=True)
    attempts = col.Int(default=0)
    note = col.Text(nullable=True, server_default="pending")
    reference = col.Uuid(as_uuid=True)
    values = col.Text()


def test_abstract_model_and_typed_columns_round_trip() -> None:
    with pytest.raises(TypeError, match="'piad' is an invalid keyword argument"):
        Order(piad=False)

    async def exercise() -> None:
        reference = uuid4()
        table = Order.__table__
        assert isinstance(table, schema.Table)
        assert tuple(column.name for column in table.primary_key) == ("number",)
        date_type = table.c.occurred_at.type
        assert isinstance(date_type, types.DateTime)
        assert date_type.timezone

        async with Engine("sqlite+aiosqlite://") as engine:
            async with engine.native.begin() as connection:
                await connection.run_sync(table.create)

            async with engine.session_factory.begin() as db:
                new_order = Order(
                    number="order-1",
                    occurred_at=datetime.now(UTC),
                    paid=False,
                    verified=None,
                    attempts=0,
                    reference=reference,
                    values="first",
                )
                row = new_order.asrow()
                assert row is new_order.asrow()
                assert row.keys() == {
                    "number",
                    "occurred_at",
                    "paid",
                    "verified",
                    "attempts",
                    "reference",
                    "values",
                }
                assert row["paid"] is False
                assert row["verified"] is None
                assert row["attempts"] == 0
                stmt = insert(Order).values(row)
                await db.execute(stmt)

                explicit_null = Order(
                    number="order-2",
                    occurred_at=datetime.now(UTC),
                    paid=True,
                    note=None,
                    reference=uuid4(),
                    values="second",
                )
                row = explicit_null.asrow()
                stmt = sqlite.native.insert(Order).values(row)
                stmt = stmt.on_conflict_do_update(
                    index_elements=[Order.number], set_={"attempts": 1}
                )
                await db.execute(stmt)
                await db.execute(stmt)

            async with engine.session_factory.begin() as db:
                stmt = select(Order).where(Order.paid.is_(False))
                order = await db.scalar(stmt)
                assert_type(order, Order | None)
                assert order is not None
                assert_type(order.paid, bool)
                assert_type(order.verified, bool | None)
                assert_type(order.note, str | None)
                assert_type(order.attempts, int)
                assert_type(order.reference, UUID | str)
                assert_type(order.values, str)
                assert order.verified is None
                assert order.attempts == 0
                assert order.note == "pending"
                assert order.reference == reference
                change = Order(attempts=2, note=None)
                changes = change.asrow()
                stmt = update(Order).where(Order.number == "order-1").values(changes)
                await db.execute(stmt)
                assert order.attempts == 2
                assert order.note is None
                assert order.asrow()["values"] == "first"

            async with engine.session() as db:
                order = await db.get(Order, "order-1")
                assert order is not None
                assert order.attempts == 2
                assert order.paid is False
                assert order.note is None
                assert order.reference == reference
                explicit_null = await db.get(Order, "order-2")
                assert explicit_null is not None
                assert explicit_null.note is None
                assert explicit_null.attempts == 1

                stmt = update(Order).where(Order.number == "order-1").values(attempts=3)
                await db.execute(stmt)

            async with engine.session() as db:
                order = await db.get(Order, "order-1")
                assert order is not None
                assert order.attempts == 2

    run(exercise())


def test_model_coexists_with_native_declarative_base() -> None:
    class NativeBase(DeclarativeBase):
        pass

    class NativeOrder(NativeBase):
        __tablename__ = "native_orders"

        number: Mapped[str] = col.Char(length=32, primary_key=True)

    assert Order(number="papilio").asrow() == {"number": "papilio"}
    assert NativeOrder(number="native").number == "native"


@pytest.mark.parametrize(
    ("columns", "native"),
    [
        (col, types),
        (postgresql.col, postgresql.native),
        (sqlite.col, sqlite.native),
        (mysql.col, mysql.native),
        (mariadb.col, mariadb.native),
        (mssql.col, mssql.native),
        (oracle.col, oracle.native),
    ],
)
def test_native_column_types_are_available_directly(
    columns: object, native: ModuleType
) -> None:
    type_bases = {
        "TypeEngine",
        "TypeDecorator",
        "UserDefinedType",
        "Variant",
        "NamedType",
    }
    exports = getattr(native, "__all__", vars(native))
    names = {
        name
        for name in exports
        if not name.startswith("_")
        and name not in type_bases
        and isinstance(candidate := getattr(native, name), type)
        and issubclass(candidate, types.TypeEngine)
    }
    assert names
    helpers = {
        name for name in dir(columns) if not name.startswith("_") and name != "FK"
    }
    assert all(name[0].isupper() and not name.isupper() for name in helpers)
    normalized = {
        name.casefold() for name in helpers if callable(getattr(columns, name))
    }
    missing: set[str] = set()
    for name in names:
        key = name.replace("_", "").casefold()
        if key not in normalized and f"sql{key}" not in normalized:
            missing.add(name)
    assert not missing


def test_column_names_preserve_distinct_native_types() -> None:
    class ColumnVariants(Model):
        metadata = schema.MetaData()
        __tablename__ = "orm_type_names"

        number = col.BigInt(primary_key=True)
        title = col.Char(32)
        fixed_code = col.SqlChar(8)
        reference = col.Uuid()
        native_reference = col.SqlUuid()
        sqlite_time = sqlite.col.SqlDateTime(storage_format="%(year)04d", nullable=True)

    table = ColumnVariants.__table__
    assert isinstance(table, schema.Table)
    assert type(table.c.title.type) is types.String
    assert type(table.c.fixed_code.type) is types.CHAR
    assert type(table.c.reference.type) is types.Uuid
    assert type(table.c.native_reference.type) is types.UUID
    assert type(table.c.sqlite_time.type) is sqlite.native.DATETIME
    assert table.c.sqlite_time.nullable


def test_dialect_fields_use_native_types_and_options() -> None:
    class PostgresEvent(Model):
        metadata = schema.MetaData()
        __tablename__ = "orm_postgres_events"

        id = postgresql.col.Int(primary_key=True)
        payload: Mapped[JSONValue] = postgresql.col.Jsonb(none_as_null=True)

    table = PostgresEvent.__table__
    assert isinstance(table, schema.Table)
    payload_type = table.c.payload.type
    assert isinstance(payload_type, postgresql.native.JSONB)
    assert payload_type.none_as_null
    ddl = schema.CreateTable(table)
    assert "payload JSONB NOT NULL" in str(
        ddl.compile(dialect=postgresql.native.dialect())
    )


def test_column_type_preserves_native_constraints_and_type_arguments() -> None:
    audit = {"label": "Audit status"}

    class PostgresAudit(Model):
        metadata = schema.MetaData()
        __tablename__ = "orm_postgres_audit"

        id = postgresql.col.BigInt(schema.Identity(start=100), primary_key=True)
        score = postgresql.col.Integer(schema.Sequence("audit_scores"))
        doubled = postgresql.col.Integer(schema.Computed("score * 2"))
        statuses = postgresql.col.Array(
            postgresql.native.ENUM("open", "closed", name="audit_status"),
            info=audit,
        )

    table = PostgresAudit.__table__
    assert isinstance(table, schema.Table)
    assert isinstance(table.c.score.default, schema.Sequence)
    assert table.c.statuses.info == audit
    status_array = cast(types.ARRAY[object], table.c.statuses.type)
    assert isinstance(status_array, postgresql.native.ARRAY)
    assert isinstance(status_array.item_type, postgresql.native.ENUM)
    ddl = schema.CreateTable(table)
    compiled = str(ddl.compile(dialect=postgresql.native.dialect()))
    assert "GENERATED BY DEFAULT AS IDENTITY (START WITH 100)" in compiled
    assert "GENERATED ALWAYS AS (score * 2) STORED" in compiled
    assert "statuses audit_status[] NOT NULL" in compiled


def test_mysql_columns_share_native_mariadb_types() -> None:
    class MariaEvent(Model):
        metadata = schema.MetaData()
        __tablename__ = "orm_maria_events"

        id: Mapped[int] = mariadb.col.SqlBigInt(unsigned=True, primary_key=True)
        tag = mariadb.col.VarChar(length=32, charset="utf8mb4", index=True)

    table = MariaEvent.__table__
    assert isinstance(table, schema.Table)
    ddl = schema.CreateTable(table)
    compiled = str(ddl.compile(dialect=mysql.native.dialect()))
    assert "BIGINT UNSIGNED" in compiled
    assert "VARCHAR(32) CHARACTER SET utf8mb4" in compiled
