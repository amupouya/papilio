from asyncio import create_task

from anyio import run
from dishka import make_async_container

from papilio_db.tortoise.context import TortoiseContext, current_db, open_context
from papilio_db.tortoise.dishka import ContextProvider
from papilio_db.tortoise.orm import Model, col


class Order(Model):
    number = col.Char(24, primary_key=True)


def test_provider_borrows_the_owner_context() -> None:
    async def exercise() -> None:
        async with open_context(
            db_url="sqlite://:memory:", modules={"shop": [__name__]}
        ) as context:
            container = make_async_container(ContextProvider(context))
            try:

                async def consume() -> None:
                    async with container() as request:
                        assert await request.get(TortoiseContext) is context
                        assert current_db() is context.db()

                await create_task(consume())
            finally:
                await container.close()
            assert context.inited
        assert not context.inited

    run(exercise)
