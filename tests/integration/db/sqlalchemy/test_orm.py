from asyncio import run
from datetime import UTC, datetime
from typing import assert_type
from uuid import UUID, uuid4

import pytest
from sqlalchemy.orm import DeclarativeBase

from papilio.db.sqlalchemy import Engine, insert, select, update
from papilio.db.sqlalchemy.dialects import sqlite
from papilio.db.sqlalchemy.orm import (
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
