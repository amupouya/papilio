from asyncio import run

from dishka import make_async_container

from papilio_db.oxyde import AsyncDatabase, execute_raw, open_pool
from papilio_db.oxyde.dishka import PoolProvider


def test_dishka_borrows_the_application_pool(database: tuple[str, str]) -> None:
    _, url = database

    async def main() -> None:
        async with open_pool(url) as pool:
            provider = PoolProvider(pool)
            container = make_async_container(provider)
            try:
                async with container() as request:
                    assert await request.get(AsyncDatabase) is pool
            finally:
                await container.close()
            rows = await execute_raw("SELECT 1 AS alive", using=pool.name)
            assert rows == [{"alive": 1}]

    run(main())
