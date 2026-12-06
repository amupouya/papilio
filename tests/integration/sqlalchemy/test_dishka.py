from asyncio import run
from datetime import datetime
from pathlib import Path

from papilio_db.sqlalchemy import (
    URL,
    AsyncEngine,
    AsyncSession,
    Engine,
    async_sessionmaker,
    create_async_engine,
)
from papilio_db.sqlalchemy.dishka import EngineProvider, make_async_container
from papilio_db.sqlalchemy.engine import AsyncAdaptedQueuePool


def test_provider_scopes_engine_and_sessions(tmp_path: Path) -> None:
    async def exercise() -> None:
        path = tmp_path / "scopes.db"
        url = URL.create("sqlite+aiosqlite", database=str(path))
        provider = EngineProvider(url, pool_size=1, max_overflow=0)
        container = make_async_container(provider)
        try:
            engine = await container.get(Engine)
            pool = engine.native.pool
            assert isinstance(pool, AsyncAdaptedQueuePool)
            assert await container.get(Engine) is engine
            assert await container.get(AsyncEngine) is engine.native
            factory = await container.get(async_sessionmaker[AsyncSession])
            assert factory is engine.session_factory

            async with engine.native.begin() as conn:
                await conn.exec_driver_sql("CREATE TABLE item (name TEXT NOT NULL)")

            async with container() as first, container() as second:
                session = await first.get(AsyncSession)
                assert await first.get(AsyncSession) is session
                assert await second.get(AsyncSession) is not session
                assert await session.ping()
                assert isinstance(await session.now(), datetime)
                connection = await session.connection()
                await connection.exec_driver_sql("INSERT INTO item VALUES ('pending')")
                assert pool.checkedout() == 1

            assert pool.checkedout() == 0
            async with engine.session() as following:
                connection = await following.connection()
                result = await connection.exec_driver_sql("SELECT count(*) FROM item")
                assert result.scalar_one() == 0
        finally:
            await container.close()

        assert engine.native.pool is not pool

    run(exercise())


def test_provider_keeps_borrowed_engine_available() -> None:
    async def exercise() -> None:
        engine = create_async_engine("sqlite+aiosqlite://")
        try:
            pool = engine.pool
            provider = EngineProvider(
                engine, session_options={"expire_on_commit": True}
            )
            container = make_async_container(provider)
            try:
                assert await container.get(AsyncEngine) is engine
                async with container() as request:
                    session = await request.get(AsyncSession)
                    assert session.sync_session.expire_on_commit
            finally:
                await container.close()
            assert engine.pool is pool
        finally:
            await engine.dispose()

    run(exercise())
