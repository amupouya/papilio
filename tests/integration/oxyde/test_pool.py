from asyncio import CancelledError, Event, create_task, run
from unittest.mock import patch

import pytest
from anyio import CancelScope
from anyio.lowlevel import checkpoint

from papilio_db.oxyde import AsyncDatabase, PoolSettings, execute_raw, open_pool
from papilio_db.oxyde.pool import get_connection


def test_open_pool_preserves_native_ownership(database: tuple[str, str]) -> None:
    _, url = database

    async def main() -> None:
        settings = PoolSettings(max_connections=3)
        async with open_pool(url, name="orders_pool", settings=settings) as pool:
            assert pool.settings is settings
            assert await get_connection(pool.name) is pool
            with pytest.raises(ValueError, match="already registered"):
                async with open_pool(url, name=pool.name):
                    pytest.fail("A second owner borrowed the same alias.")
            async with open_pool(url, name="audit_pool") as audit:
                assert await get_connection(audit.name) is audit
                assert await execute_raw("SELECT 1 AS alive", using=audit.name) == [
                    {"alive": 1}
                ]
            assert not audit.connected
            assert await execute_raw("SELECT 1 AS alive", using=pool.name) == [
                {"alive": 1}
            ]
        assert not pool.connected
        with pytest.raises(KeyError):
            await get_connection(pool.name)

    run(main())


def test_cancelled_startup_releases_a_pool_created_in_rust() -> None:
    async def main() -> None:
        initialized = Event()
        release = Event()
        url = "sqlite::memory:"
        alias = "cancelled_startup"

        async def read_backend(_name: str) -> str:
            # The native pool exists by the time Oxyde reads its backend.
            initialized.set()
            await release.wait()
            return "sqlite"

        async def owner() -> None:
            async with open_pool(url, name=alias):
                pytest.fail("A cancelled pool startup yielded a connection.")

        with patch("oxyde.db.pool._pool_backend", side_effect=read_backend):
            task = create_task(owner())
            await initialized.wait()
            task.cancel()
            release.set()
            with pytest.raises(CancelledError):
                await task

        async with open_pool(url, name=alias) as reopened:
            assert reopened.connected

    run(main())


def test_open_pool_closes_on_cancellation(database: tuple[str, str]) -> None:
    _, url = database

    async def main() -> None:
        entered = Event()
        wait = Event()

        async def owner() -> None:
            async with open_pool(url, name="cancelled_pool"):
                entered.set()
                await wait.wait()

        task = create_task(owner())
        await entered.wait()
        pool: AsyncDatabase = await get_connection("cancelled_pool")
        task.cancel()
        with pytest.raises(CancelledError):
            await task
        assert not pool.connected
        async with open_pool(url, name=pool.name) as reopened:
            assert reopened.connected

    run(main())


def test_open_pool_closes_before_anyio_scope_exit(database: tuple[str, str]) -> None:
    _, url = database

    async def main() -> None:
        pool: AsyncDatabase | None = None
        with CancelScope() as scope:
            async with open_pool(url, name="cancelled_scope") as opened:
                pool = opened
                scope.cancel()
                await checkpoint()
        assert pool is not None
        assert not pool.connected

    run(main())
