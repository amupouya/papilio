from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from anyio import run

from papilio_db.tools.exceptions import ConflictExc
from papilio_db.tortoise import transactions
from papilio_db.tortoise.context import current_db, now, open_context, ping
from papilio_db.tortoise.orm import Model, Q, QuerySet, col
from papilio_db.tortoise.repos import QueryRepo, Repo, handle_errors

SUFFIX = uuid4().hex[:8]


class Customer(Model):
    number: col.Field[str] = col.Char(24, primary_key=True)

    class Meta(Model.Meta):
        table = f"tc_{SUFFIX}"


class Order(Model):
    number: col.Field[str] = col.Char(24, primary_key=True)
    customer: col.ForeignKeyRelation[Customer] = col.FK(
        "shop.Customer", related_name="orders"
    )
    memo: col.Field[str | None] = col.Char(40, null=True)
    paid: col.Field[bool] = col.Bool(default=False)

    class Meta(Model.Meta):
        table = f"to_{SUFFIX}"


class Orders(Repo[Order]):
    def unpaid(self) -> QuerySet[Order]:
        return self.model.filter(paid=False).order_by("number")


def test_native_repository_contract(tortoise_backend: tuple[str, str]) -> None:
    dialect, url = tortoise_backend

    async def exercise() -> None:
        async with open_context(db_url=url, modules={"shop": [__name__]}) as ctx:
            await ctx.generate_schemas()
            orders = Orders()
            client = current_db()
            try:
                assert await ping(client)
                stamp = await now(client)
                assert stamp.tzinfo == UTC
                assert abs(stamp - datetime.now(UTC)) < timedelta(minutes=5)

                @transactions.atomic()
                async def pay(number: str) -> int:
                    count = await orders.update_by_pk(number, paid=True)
                    return count

                async with transactions.atomic() as db:
                    reader = QueryRepo(db)
                    assert reader.db is db is current_db()
                    assert reader.db is not client
                    customer = await Customer.create(number="c1")
                    row = await orders.create(
                        Order(number="A", customer=customer, memo="keep")
                    )
                    assert row.number == "A"
                    rows = [Order(number=key, customer=customer) for key in ("B", "C")]
                    assert await orders.create_many(rows, batch_size=1) == 2
                    assert await orders.create_many([]) == 0
                    assert await pay("A") == 1
                    paid = await orders.get_by_pk("A")
                    assert paid is not None and paid.paid and paid.memo == "keep"
                    async with transactions.atomic() as joined:
                        assert joined is db
                    batch = await orders.unpaid()
                    assert [item.number for item in batch] == ["B", "C"]
                    for item in batch:
                        item.memo = item.number
                    assert (
                        await orders.update_many(batch, fields=["memo"], batch_size=1)
                        == 2
                    )
                    stmt = orders.model.filter(paid=False).select_related("customer")
                    linked = await stmt
                    assert {item.customer.number for item in linked} == {"c1"}
                    assert await orders.delete_by_pks([]) == 0
                    assert await orders.delete_where(Q(number="C")) == 1

                assert current_db() is client
                assert await orders.get_by_pk("C") is None
                remaining = await orders.get_by_pks(["A", "B"])
                assert {item.number for item in remaining} == {"A", "B"}

                with pytest.raises(ConflictExc) as repo_error, handle_errors(dialect):
                    async with transactions.atomic():
                        await orders.create_many(
                            [
                                Order(number="rollback", customer=customer),
                                Order(number="A", customer=customer),
                            ],
                            batch_size=1,
                        )
                assert await orders.get_by_pk("rollback") is None
                with pytest.raises(ConflictExc) as direct_error, handle_errors(dialect):
                    await Order.create(number="A", customer=customer)
                assert repo_error.value.dialect == direct_error.value.dialect == dialect
                assert repo_error.value.native_code == direct_error.value.native_code
                assert repo_error.value.__cause__ is not None
                if dialect in {"sqlite", "postgresql"}:
                    assert direct_error.value.columns == ("number",)

                if dialect == "postgresql":
                    constraint = f"uq_memo_{SUFFIX}"
                    await client.execute_script(
                        f"ALTER TABLE to_{SUFFIX} ADD CONSTRAINT {constraint} "
                        "UNIQUE (memo) DEFERRABLE INITIALLY DEFERRED"
                    )
                    with pytest.raises(ConflictExc) as commit_error, handle_errors():
                        async with transactions.atomic():
                            count = await orders.update_by_pks(["A", "B"], memo="same")
                            assert count == 2
                    assert commit_error.value.constraint == constraint
                    assert commit_error.value.columns == ("memo",)
                    original = await orders.get_by_pk("A")
                    assert original is not None and original.memo == "keep"
            finally:
                quote = "`" if dialect in {"mysql", "mariadb"} else '"'
                await client.execute_script(f"DROP TABLE {quote}to_{SUFFIX}{quote}")
                await client.execute_script(f"DROP TABLE {quote}tc_{SUFFIX}{quote}")

    run(exercise)
