from asyncio import CancelledError, current_task, run, sleep
from pathlib import Path
from typing import assert_type

import pytest

from papilio_db.sqlalchemy import (
    URL,
    AsyncEngine,
    SyncEngine,
    create_async_engine,
    create_engine,
    open_async_engine,
    open_engine,
)
from papilio_db.sqlalchemy.engine import AsyncAdaptedQueuePool, NullPool


def test_async_scope_closes_owned_engine_after_cancellation(tmp_path: Path) -> None:
    async def exercise() -> None:
        database = tmp_path / "engine.db"
        url = URL.create("sqlite+aiosqlite", database=str(database))
        engine: AsyncEngine | None = None
        pool: AsyncAdaptedQueuePool | None = None
        with pytest.raises(CancelledError):
            async with open_async_engine(url, pool_size=1, max_overflow=0) as owned:
                assert_type(owned, AsyncEngine)
                engine = owned
                native_pool = owned.pool
                assert isinstance(native_pool, AsyncAdaptedQueuePool)
                pool = native_pool
                assert pool.size() == 1
                async with owned.connect() as connection:
                    result = await connection.exec_driver_sql("SELECT 1")
                    assert result.scalar_one() == 1
                task = current_task()
                assert task is not None
                task.cancel()
                await sleep(0)

        assert engine is not None
        assert pool is not None
        assert engine.pool is not pool
        assert pool.checkedout() == 0

    run(exercise())


def test_async_scope_borrows_existing_engine() -> None:
    async def exercise() -> None:
        engine = create_async_engine("sqlite+aiosqlite://", poolclass=NullPool)
        try:
            pool = engine.pool
            async with open_async_engine(engine) as borrowed:
                assert borrowed is engine
            assert engine.pool is pool
            with pytest.raises(TypeError, match="Engine options require a URL"):
                async with open_async_engine(engine, echo=True):
                    pytest.fail("Engine options were accepted for a borrowed engine")
        finally:
            await engine.dispose()

    run(exercise())


def test_sync_scope_closes_owned_engine_after_error() -> None:
    engine: SyncEngine | None = None
    pool: NullPool | None = None
    with pytest.raises(ValueError, match="application error"):
        with open_engine("sqlite://", poolclass=NullPool) as owned:
            assert_type(owned, SyncEngine)
            engine = owned
            native_pool = owned.pool
            assert isinstance(native_pool, NullPool)
            pool = native_pool
            with owned.connect() as connection:
                result = connection.exec_driver_sql("SELECT 1")
                assert result.scalar_one() == 1
            raise ValueError("application error")

    assert engine is not None
    assert pool is not None
    assert engine.pool is not pool


def test_sync_scope_borrows_existing_engine() -> None:
    engine = create_engine("sqlite://")
    try:
        pool = engine.pool
        with open_engine(engine) as borrowed:
            assert borrowed is engine
        assert engine.pool is pool
    finally:
        engine.dispose()
