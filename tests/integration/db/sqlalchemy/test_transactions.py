from asyncio import run
from pathlib import Path
from typing import assert_type

import pytest
from sqlalchemy.exc import InvalidRequestError

from papilio.db.sqlalchemy import URL, AsyncSession, Engine, transactions
from papilio.db.sqlalchemy.engine import AsyncAdaptedQueuePool


class OperationError(Exception):
    pass


async def prepare(engine: Engine) -> None:
    async with engine.native.begin() as connection:
        await connection.exec_driver_sql("CREATE TABLE entry (number INTEGER)")


async def add(db: AsyncSession, number: int) -> None:
    conn = await db.connection()
    await conn.exec_driver_sql("INSERT INTO entry VALUES (?)", (number,))


async def entries(engine: Engine) -> list[int]:
    async with engine.native.connect() as connection:
        result = await connection.exec_driver_sql(
            "SELECT number FROM entry ORDER BY number"
        )
        return [int(number) for number in result.scalars()]


@transactions.atomic()
async def write(number: int) -> int:
    await add(transactions.current_session(), number)
    return number


def test_owned_session_commits_and_nested_savepoint_isolated(tmp_path: Path) -> None:
    async def exercise() -> None:
        url = URL.create("sqlite+aiosqlite", database=str(tmp_path / "atomic.db"))
        async with Engine(url, connect_args={"autocommit": False}) as engine:
            await prepare(engine)
            pool = engine.native.pool
            assert isinstance(pool, AsyncAdaptedQueuePool)
            async with engine.session() as db:
                with transactions.use_session(db):
                    async with transactions.atomic() as active:
                        assert active is db
                        with pytest.raises(OperationError):
                            async with transactions.begin_nested() as borrowed:
                                assert borrowed is db
                                await add(db, 2)
                                raise OperationError()
                        await add(db, 1)
                        await add(db, 3)
            assert await entries(engine) == [1, 3]
            assert pool.checkedout() == 0

            async with engine.session() as db:
                with transactions.use_session(db), pytest.raises(OperationError):
                    async with transactions.atomic():
                        async with transactions.begin_nested():
                            await add(db, 4)
                        await add(db, 5)
                        raise OperationError()
            assert await entries(engine) == [1, 3]
            assert pool.checkedout() == 0

    run(exercise())


def test_atomic_leaves_an_existing_transaction_with_its_owner() -> None:
    async def exercise() -> None:
        async with Engine(
            "sqlite+aiosqlite://", connect_args={"autocommit": False}
        ) as engine:
            await prepare(engine)
            async with engine.session() as db:
                with transactions.use_session(db):
                    result = await write(1)
                    assert_type(result, int)
                    assert result == 1
                    with pytest.raises(
                        RuntimeError, match="requires an active transaction"
                    ):
                        async with transactions.begin_nested():
                            pytest.fail("A savepoint started without a transaction")

                    connection = await db.connection()
                    await connection.exec_driver_sql("SELECT 1")
                    with pytest.raises(InvalidRequestError, match="already begun"):
                        await write(2)
                    async with transactions.begin_nested():
                        await add(db, 3)
                    assert db.in_transaction()
                    await db.rollback()
            assert await entries(engine) == [1]

    run(exercise())


def test_atomic_services_share_one_transaction() -> None:
    @transactions.atomic()
    async def record_payment(number: int, *, fail: bool = False) -> None:
        db = transactions.current_session()
        await add(db, number)
        assert not db.in_nested_transaction()
        if fail:
            raise OperationError()

    @transactions.atomic()
    async def checkout(number: int, *, fail_payment: bool = False) -> None:
        await record_payment(number, fail=fail_payment)
        await add(transactions.current_session(), number + 1)

    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine:
            await prepare(engine)
            async with engine.session() as db:
                with transactions.use_session(db):
                    await record_payment(1)
                    await checkout(2)
                    with pytest.raises(OperationError):
                        await checkout(4, fail_payment=True)
                    with pytest.raises(OperationError):
                        async with db.begin():
                            await checkout(5)
                            raise OperationError()
                    assert not db.in_transaction()
            assert await entries(engine) == [1, 2, 3]

    run(exercise())


def test_core_connection_savepoint_leaves_commit_with_owner() -> None:
    async def exercise() -> None:
        async with Engine(
            "sqlite+aiosqlite://", connect_args={"autocommit": False}
        ) as engine:
            await prepare(engine)
            async with engine.native.connect() as connection:
                outer = await connection.begin()
                async with AsyncSession(
                    bind=connection, join_transaction_mode="create_savepoint"
                ) as db:
                    with transactions.use_session(db):
                        await write(1)
                assert outer.is_active
                await outer.rollback()
                assert not connection.closed
            assert await entries(engine) == []

    run(exercise())


def test_atomic_requires_a_bound_session() -> None:
    async def exercise() -> None:
        with pytest.raises(RuntimeError, match="use_session"):
            await write(1)

    run(exercise())
