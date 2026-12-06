from __future__ import annotations

from asyncio import run
from typing import assert_type

import pytest
from sqlalchemy.exc import InvalidRequestError

from papilio_db.sqlalchemy import Engine, insert, select
from papilio_db.sqlalchemy.dialects import postgresql
from papilio_db.sqlalchemy.orm import (
    Mapped,
    Model,
    col,
    joinedload,
    rel,
    schema,
    selectinload,
    types,
)
from papilio_db.tools.exceptions import ForeignKeyExc

_metadata = schema.MetaData()
order_tags = schema.Table(
    "order_tags",
    _metadata,
    schema.Column("order_id", types.Integer, col.FK("orders.id"), primary_key=True),
    schema.Column("tag_id", types.Integer, col.FK("tags.id"), primary_key=True),
)


class Customer(Model):
    metadata = _metadata
    __tablename__ = "customers"

    id = col.BigInt(primary_key=True)
    orders: Mapped[list[CustomerOrder]] = rel(back_populates="customer", lazy="raise")


class CustomerOrder(Model):
    metadata = _metadata
    __tablename__ = "orders"

    id = col.Int(primary_key=True)
    customer_id = col.BigInt(col.FK("customers.id"), index=True)
    customer: Mapped[Customer] = rel(back_populates="orders", lazy="raise")
    tags: Mapped[list[Tag]] = rel(
        secondary=order_tags, back_populates="orders", lazy="raise"
    )


class Tag(Model):
    metadata = _metadata
    __tablename__ = "tags"

    id = col.Int(primary_key=True)
    orders: Mapped[list[CustomerOrder]] = rel(
        secondary=order_tags, back_populates="tags", lazy="raise"
    )


def test_foreign_key_keeps_dialect_type_arguments() -> None:
    class TagReference(Model):
        metadata = schema.MetaData()
        __tablename__ = "tag_references"

        id = postgresql.col.Int(primary_key=True)
        code = postgresql.col.VarChar(32, unique=True)
        parent_code = postgresql.col.VarChar(
            32,
            postgresql.col.FK("tag_references.code", ondelete="SET NULL"),
            nullable=True,
        )

    assert_type(TagReference().parent_code, str | None)
    assert postgresql.col.FK is schema.ForeignKey
    table = TagReference.__table__
    assert isinstance(table, schema.Table)
    assert isinstance(table.c.parent_code.type, types.VARCHAR)
    assert table.c.parent_code.type.length == 32
    foreign_key = next(iter(table.c.parent_code.foreign_keys))
    assert foreign_key.column is table.c.code
    assert foreign_key.ondelete == "SET NULL"


def test_foreign_key_and_relationships_use_native_async_loading() -> None:
    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine:
            async with engine.native.begin() as connection:
                await connection.exec_driver_sql("PRAGMA foreign_keys=ON")
                await connection.run_sync(_metadata.create_all)

            async with engine.session_factory.begin() as db:
                await db.execute(insert(Customer).values(id=1))
                order = CustomerOrder(id=2, customer_id=1)
                assert order.asrow() == {"id": 2, "customer_id": 1}
                stmt = insert(CustomerOrder).values(order.asrow())
                await db.execute(stmt)
                await db.execute(insert(Tag).values(id=3))
                await db.execute(insert(order_tags).values(order_id=2, tag_id=3))

            async with engine.session() as db:
                customer = await db.get(Customer, 1)
                assert customer is not None
                with pytest.raises(InvalidRequestError, match="lazy='raise'"):
                    _ = customer.orders

                stmt = select(Customer).options(
                    selectinload(Customer.orders).selectinload(CustomerOrder.tags)
                )
                assert await db.scalar(stmt) is customer
                assert_type(customer.orders, list[CustomerOrder])
                assert len(customer.orders) == 1
                order = customer.orders[0]
                assert order.id == 2
                assert_type(order.tags, list[Tag])
                assert [tag.id for tag in order.tags] == [3]

                order_stmt = select(CustomerOrder).options(
                    joinedload(CustomerOrder.customer)
                )
                assert await db.scalar(order_stmt) is order
                assert_type(order.customer, Customer)
                assert order.customer is customer

            with pytest.raises(ForeignKeyExc) as failure:
                async with engine.session_factory.begin() as db:
                    stmt = insert(CustomerOrder).values(id=4, customer_id=999)
                    await db.execute(stmt)
            assert failure.value.native_code == 787

    run(exercise())
