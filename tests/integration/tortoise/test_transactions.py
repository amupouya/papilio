from uuid import uuid4

import pytest
from anyio import run
from tortoise import fields
from tortoise.models import Model

from papilio_db.tortoise.context import current_db, open_context
from papilio_db.tortoise.transactions import atomic, in_transaction

TABLE = f"tortoise_transactions_{uuid4().hex[:12]}"


class TransactionEntry(Model):
    id = fields.IntField(primary_key=True)
    number = fields.IntField(unique=True)

    class Meta(Model.Meta):
        table = TABLE


def test_native_transactions_share_the_outer_transaction_and_use_savepoints(
    tortoise_backend: tuple[str, str],
) -> None:
    backend, url = tortoise_backend

    @atomic()
    async def write_entry(identifier: int) -> int:
        await TransactionEntry.create(number=identifier)
        return identifier

    async def exercise() -> None:
        async with open_context(db_url=url, modules={"models": [__name__]}) as orm:
            await orm.generate_schemas()
            try:
                async with in_transaction():
                    assert await write_entry(1) == 1
                    if backend != "oracle":
                        with pytest.raises(RuntimeError, match="savepoint"):
                            async with in_transaction():
                                assert await TransactionEntry.filter(number=1).exists()
                                await TransactionEntry.create(number=2)
                                raise RuntimeError("savepoint")
                    assert await write_entry(3) == 3

                with pytest.raises(RuntimeError, match="outer"):
                    async with in_transaction():
                        assert await write_entry(4) == 4
                        raise RuntimeError("outer")

                rows = (
                    await TransactionEntry.all()
                    .order_by("number")
                    .values_list("number", flat=True)
                )
                assert rows == [1, 3]
            finally:
                quote = "`" if backend in {"mysql", "mariadb"} else '"'
                await orm.db().execute_script(f"DROP TABLE {quote}{TABLE}{quote}")

    run(exercise)


def test_atomic_uses_the_context_default_with_multiple_aliases() -> None:
    config = {
        "connections": {"other": "sqlite://:memory:", "default": "sqlite://:memory:"},
        "apps": {"models": {"models": [__name__], "default_connection": "default"}},
    }

    async def exercise() -> None:
        async with open_context(config):
            default = current_db()
            other = current_db("other")
            async with atomic() as outer:
                assert outer is current_db("default")
                assert current_db("other") is other
                async with atomic("other") as inner:
                    assert inner is current_db("other")
                    async with atomic() as joined:
                        assert joined is outer
            assert current_db() is default

    run(exercise)
