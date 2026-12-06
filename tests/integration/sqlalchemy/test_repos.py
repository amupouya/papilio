from asyncio import run
from collections.abc import Sequence
from typing import assert_type, cast

import pytest

from papilio_db.sqlalchemy import Engine, select, transactions
from papilio_db.sqlalchemy.dialects import sqlite
from papilio_db.sqlalchemy.orm import Mapped, Model, col, schema
from papilio_db.sqlalchemy.queries import ExecutionOptions, values_grid
from papilio_db.sqlalchemy.repos import IdRepo, QueryRepo


class Order(Model):
    __tablename__ = "repo_orders"

    id: Mapped[int] = col.Int(primary_key=True)
    number: Mapped[str] = col.Text(unique=True)
    paid: Mapped[bool] = col.Bool(name="paid_flag", server_default="0")
    note: Mapped[str | None] = col.Text(nullable=True, server_default="pending")


class Orders(IdRepo[Order]):
    pass


class SQLiteOrders(sqlite.IdRepo[Order]):
    pass


def test_portable_repo_model_keys_and_transaction() -> None:
    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine:
            async with engine.native.begin() as conn:
                await conn.run_sync(cast(schema.Table, Order.__table__).create)
            async with engine.session() as db:
                repo = Orders(db)
                assert_type(repo.model, type[Order])
                assert QueryRepo(db).db is db
                with transactions.use_session(db):
                    async with transactions.atomic():
                        assert await repo.create(Order(id=1, number="A")) == 1
                        assert (
                            await repo.create_many(
                                [
                                    Order(id=2, number="B"),
                                    Order(id=3, number="C", note=None),
                                ]
                            )
                            == 2
                        )
                    with pytest.raises(RuntimeError, match="rollback"):
                        async with transactions.atomic():
                            assert (
                                await repo.update_by_key(
                                    Order.number, "A", Order(note=None)
                                )
                                == 1
                            )
                            assert (
                                await repo.update_by_ids([2, 3], Order(paid=True)) == 2
                            )
                            assert await repo.delete_by_id(1) == 1
                            assert await repo.delete_by_ids([]) == 0
                            raise RuntimeError("rollback")
                    async with transactions.atomic():
                        rows = await repo.get_by_ids([1, 2, 3])
                        assert_type(rows, Sequence[Order])
                        assert {row.number: (row.paid, row.note) for row in rows} == {
                            "A": (False, "pending"),
                            "B": (False, "pending"),
                            "C": (False, None),
                        }

    run(exercise())


def test_sqlite_repo_returns_affected_models() -> None:
    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine:
            async with engine.native.begin() as conn:
                await conn.run_sync(cast(schema.Table, Order.__table__).create)
            async with engine.session_factory.begin() as db:
                repo = SQLiteOrders(db)
                original = await repo.create(Order(id=1, number="A"))
                assert_type(original, Order)
                assert original.note == "pending"
                updated = await repo.update_by_id(1, Order(paid=True))
                assert_type(updated, Order | None)
                assert updated is not None and updated is original and updated.paid
                assert await repo.update_by_id(99, Order(paid=False)) is None
                stmt = sqlite.upsert(
                    Order,
                    Order(id=1, number="A", paid=False),
                    keys=[Order.id],
                    update=[Order.paid],
                )
                options = ExecutionOptions(populate_existing=True)
                refreshed = await db.scalar(
                    stmt.returning(Order), execution_options=options
                )
                assert refreshed is original and not original.paid
                removed = await repo.delete_by_id(1)
                assert_type(removed, Order | None)
                assert removed is not None and removed.number == "A"
                assert await repo.delete_by_id(1) is None
                assert await repo.delete_by_ids([2, 3]) == []

    run(exercise())


def test_values_grid_uses_column_order_and_batch_upsert_rejects_mixed_fields() -> None:
    rows = [Order(id=1, paid=False), Order(paid=True, id=2)]
    grid = values_grid(rows, Order.id, Order.paid).cte()

    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine, engine.session() as db:
            result = await db.execute(
                select(grid.c.id, grid.c.paid).order_by(grid.c.id)
            )
            assert result.all() == [(1, False), (2, True)]

    run(exercise())
    with pytest.raises(ValueError, match="same fields"):
        sqlite.upsert_many(
            Order, [*rows, Order(id=3)], keys=[Order.id], update=[Order.paid]
        )
