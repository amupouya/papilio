from asyncio import create_task, run, sleep
from collections.abc import Callable
from pathlib import Path
from typing import assert_type

import pytest
from anyio import CancelScope
from sqlalchemy.exc import InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncSession as NativeAsyncSession

from papilio_db.sqlalchemy import URL, AsyncSession, Engine, transactions
from papilio_db.sqlalchemy.dishka import (
    EngineProvider,
    FromDishka,
    Provider,
    Scope,
    SessionHandler,
    make_async_container,
    provide,  # pyright: ignore[reportUnknownVariableType]
    session,
)
from papilio_db.sqlalchemy.engine import AsyncAdaptedQueuePool


class OperationError(Exception):
    pass


async def prepare(engine: Engine) -> None:
    async with engine.native.begin() as connection:
        await connection.exec_driver_sql("CREATE TABLE entry (number INTEGER)")


async def add(db: NativeAsyncSession, number: int) -> None:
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
                async with NativeAsyncSession(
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


class Ledger:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db


class Billing:
    def __init__(self, ledger: Ledger) -> None:
        self.ledger = ledger

    @transactions.atomic()
    async def settle(self, number: int, cancel: Callable[[], None] | None) -> None:
        assert transactions.current_session() is self.ledger.db
        await add(self.ledger.db, number)
        if cancel is not None:
            cancel()
            await sleep(0)
        if number == 2:
            raise OperationError()


class Handler(SessionHandler):
    @session
    async def call(
        self,
        billing: FromDishka[Billing],
        number: int,
        cancel: Callable[[], None] | None = None,
    ) -> None:
        if number == 3:
            await create_task(billing.settle(number, cancel))
        else:
            await billing.settle(number, cancel)


class BillingProvider(Provider):
    ledger = provide(Ledger, scope=Scope.REQUEST)
    billing = provide(Billing, scope=Scope.REQUEST)
    handler = provide(Handler, scope=Scope.APP)


def test_plain_service_uses_dishka_session_and_cleans_up_on_failure() -> None:
    async def exercise() -> None:
        app = make_async_container(
            EngineProvider("sqlite+aiosqlite://"), BillingProvider()
        )
        try:
            engine = await app.get(Engine)
            await prepare(engine)
            handler = await app.get(Handler)
            await handler.call(1)
            with pytest.raises(OperationError):
                await handler.call(2)
            with pytest.raises(RuntimeError, match="separate database session"):
                await handler.call(3)
            with CancelScope() as scope:
                await handler.call(4, scope.cancel)
            assert scope.cancelled_caught
            assert await entries(engine) == [1]
            with pytest.raises(RuntimeError, match="use_session"):
                transactions.current_session()
        finally:
            await app.close()

    run(exercise())


def test_named_provider_keeps_nested_blocks_on_the_selected_session() -> None:
    async def exercise() -> None:
        main_engine = EngineProvider("sqlite+aiosqlite://")
        ledger_engine = EngineProvider(
            "sqlite+aiosqlite://",
            component="ledger",
            connect_args={"autocommit": False},
        )
        app = make_async_container(main_engine, ledger_engine, BillingProvider())
        try:
            main = await app.get(Engine)
            ledger = await app.get(Engine, component="ledger")
            await prepare(main)
            await prepare(ledger)
            async with app() as request:
                primary = await request.get(AsyncSession)
                db = await request.get(AsyncSession, component="ledger")
                with transactions.use_session(primary):
                    with transactions.use_session(db):
                        await write(1)
                    assert transactions.current_session() is primary
            assert await entries(main) == []
            assert await entries(ledger) == [1]
        finally:
            await app.close()

    run(exercise())
