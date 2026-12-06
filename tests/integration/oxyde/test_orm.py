from asyncio import create_task, run

import pytest
from anyio import CancelScope
from anyio.lowlevel import checkpoint

from papilio_db.oxyde import execute_raw, handle_errors, open_pool, transactions
from papilio_db.oxyde.orm import Field, Model, Query, create_tables
from papilio_db.tools.exceptions import ConflictExc, NoResultExc


class Customer(Model):
    id: int | None = Field(default=None, db_pk=True)
    name: str

    class Meta:
        is_table = True
        table_name = "papilio_oxyde_customers"


class Order(Model):
    id: int | None = Field(default=None, db_pk=True)
    number: str = Field(db_unique=True, max_length=32)
    paid: bool = False
    customer: Customer | None = Field(default=None, db_on_delete="CASCADE")

    class Meta:
        is_table = True
        table_name = "papilio_oxyde_orders"


class Abort(Exception):
    pass


async def drop_test_tables(using: str) -> None:
    await execute_raw("DROP TABLE IF EXISTS papilio_oxyde_orders", using=using)
    await execute_raw("DROP TABLE IF EXISTS papilio_oxyde_customers", using=using)


def test_native_queries_and_errors(database: tuple[str, str]) -> None:
    dialect, url = database

    async def main() -> None:
        async with open_pool(url, name="orders") as pool:
            await create_tables(pool)
            try:
                using = pool.name
                customer = await Customer.objects.create(name="Ada", using=using)
                first = await Order.objects.create(
                    number="A", customer_id=customer.id, using=using
                )
                second = await Order.objects.create(number="B", using=using)
                assert first.id is not None
                assert second.id is not None
                stmt: Query[Order] = Order.objects.filter(number__in=["A", "B"])
                rows: list[Order] = await stmt.order_by("number").all(using=using)
                assert [row.id for row in rows] == [first.id, second.id]
                related = Order.objects.filter(number="A").join("customer")
                linked = await related.get(using=using)
                assert linked.customer == customer

                first.paid = True
                changed = await Order.objects.bulk_update(
                    [first, second], ["paid"], using=using
                )
                assert changed >= 1
                assert await Order.objects.filter(paid=True).count(using=using) == 1

                async with transactions.atomic(using=using) as transaction:
                    returned: list[Order] = await stmt.update(
                        paid=True, returning=True, client=transaction
                    )
                    assert {row.number for row in returned if row.paid} == {"A", "B"}

                with pytest.raises(ConflictExc) as conflict:
                    with handle_errors(dialect=pool.backend):
                        await Order.objects.create(number="A", using=using)
                assert conflict.value.dialect == pool.backend
                assert conflict.value.__cause__ is not None

                placeholder = "$1" if dialect == "postgresql" else "?"
                sql = (
                    "INSERT INTO papilio_oxyde_orders (number, paid) "
                    f"VALUES ({placeholder}, FALSE)"
                )
                with pytest.raises(ConflictExc):
                    with handle_errors(dialect=dialect):
                        await execute_raw(sql, ["A"], using=using)

                assert await stmt.delete(using=using) == 2
                with pytest.raises(NoResultExc):
                    with handle_errors(dialect=dialect):
                        await Order.objects.get(number="A", using=using)
            finally:
                await drop_test_tables(pool.name)

    run(main())


def test_joined_transactions_and_native_savepoints(database: tuple[str, str]) -> None:
    _, url = database

    async def main() -> None:
        async with open_pool(url, name="orders") as pool:
            await create_tables(pool)
            try:
                using = pool.name

                @transactions.atomic(using=using)
                async def add_order(number: str) -> None:
                    assert transactions.get_transaction_depth(pool.name) == 1
                    await Order.objects.create(number=number, using=using)

                async def task_depth() -> int:
                    return transactions.get_transaction_depth(pool.name)

                with pytest.raises(Abort):
                    async with transactions.atomic(using=using):
                        await add_order("rolled back")
                        raise Abort
                assert await Order.objects.count(using=using) == 0

                with CancelScope() as scope:
                    async with transactions.atomic(using=using):
                        await add_order("cancelled")
                        scope.cancel()
                        await checkpoint()
                assert await Order.objects.count(using=using) == 0

                async with transactions.atomic(using=using) as outer:
                    await add_order("committed")
                    child = create_task(task_depth())
                    assert await child == 0
                    with pytest.raises(Abort):
                        async with transactions.begin_nested(using=using) as nested:
                            assert nested is outer
                            assert transactions.get_transaction_depth(pool.name) == 2
                            await Order.objects.create(number="savepoint", using=using)
                            raise Abort

                rows = await Order.objects.all(using=using)
                assert [order.number for order in rows] == ["committed"]
            finally:
                await drop_test_tables(pool.name)

    run(main())
