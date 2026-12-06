from asyncio import gather, run, sleep
from collections.abc import Callable
from inspect import signature
from pathlib import Path
from typing import assert_type

import pytest
from anyio import CancelScope

from papilio_db.sqlalchemy import URL, AsyncEngine, AsyncSession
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


class Repository:
    def __init__(self, database_session: AsyncSession) -> None:
        self.session = database_session


class Audit:
    def __init__(self, database_session: AsyncSession) -> None:
        self.session = database_session


class Orders(SessionHandler):
    @session
    async def call(
        self,
        repository: FromDishka[Repository],
        order_id: int,
        *,
        label: str = "order",
        audit: FromDishka[Audit],
    ) -> tuple[str, AsyncSession]:
        assert repository.session is audit.session
        connection = await repository.session.connection()
        await connection.exec_driver_sql("SELECT 1")
        if order_id < 0:
            raise ValueError("Invalid order")
        return f"{label}-{order_id}", repository.session

    @session
    async def nested(self, repository: FromDishka[Repository]) -> bool:
        _, child_session = await self.call(42)
        return child_session is repository.session

    @session
    async def echo(self, *, label: str) -> str:
        return label

    @session
    async def cancel(
        self, repository: FromDishka[Repository], cancel: Callable[[], None]
    ) -> None:
        await repository.session.connection()
        cancel()
        await sleep(0)


class OrderRepositories(Provider):
    repository = provide(Repository, scope=Scope.REQUEST)
    audit = provide(Audit, scope=Scope.REQUEST)


class RequestOrders(OrderRepositories):
    orders = provide(Orders, scope=Scope.REQUEST)


class AppOrders(OrderRepositories):
    orders = provide(Orders, scope=Scope.APP)


def test_handler_uses_injected_request_and_preserves_caller_signature(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def no_reflection(*_args: object, **_kwargs: object) -> None:
        pytest.fail("A method call repeated decoration-time reflection.")

    module = "papilio_db.sqlalchemy.dishka._session"
    monkeypatch.setattr(f"{module}.signature", no_reflection)
    monkeypatch.setattr(f"{module}.get_type_hints", no_reflection)
    monkeypatch.setattr(f"{module}.default_parse_dependency", no_reflection)

    async def exercise() -> None:
        url = URL.create("sqlite+aiosqlite", database=str(tmp_path / "request.db"))
        app = make_async_container(EngineProvider(url), RequestOrders())
        try:
            engine = await app.get(AsyncEngine)
            pool = engine.pool
            assert isinstance(pool, AsyncAdaptedQueuePool)
            async with app() as request:
                orders = await request.get(Orders)
                result = await orders.call(42, label="item")
                assert_type(result, tuple[str, AsyncSession])
                assert result == ("item-42", await request.get(AsyncSession))
                assert tuple(signature(orders.call).parameters) == ("order_id", "label")
                with pytest.raises(TypeError, match="through Dishka"):
                    await orders.call(42, audit=None)
                assert await orders.nested()
                assert await orders.echo(label="ready") == "ready"
                assert pool.checkedout() == 1
            assert pool.checkedout() == 0
        finally:
            await app.close()

    run(exercise())


def test_app_handler_opens_independent_requests_and_releases_connections(
    tmp_path: Path,
) -> None:
    async def exercise() -> None:
        url = URL.create("sqlite+aiosqlite", database=str(tmp_path / "app.db"))
        app = make_async_container(EngineProvider(url), AppOrders())
        try:
            orders = await app.get(Orders)
            engine = await app.get(AsyncEngine)
            pool = engine.pool
            assert isinstance(pool, AsyncAdaptedQueuePool)
            first, second = await gather(orders.call(1), orders.call(order_id=2))
            assert (first[0], second[0]) == ("order-1", "order-2")
            assert first[1] is not second[1]
            assert pool.checkedout() == 0

            with pytest.raises(ValueError, match="Invalid order"):
                await orders.call(-1)
            assert pool.checkedout() == 0

            with CancelScope() as cancellation:
                await orders.cancel(cancellation.cancel)
            assert cancellation.cancelled_caught
            assert pool.checkedout() == 0
        finally:
            await app.close()

    run(exercise())
