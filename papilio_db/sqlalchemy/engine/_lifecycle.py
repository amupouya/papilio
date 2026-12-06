from asyncio import CancelledError, create_task, shield
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager

from .._internal._exceptions import enable_exceptions
from ._native import URL, AsyncEngine, create_async_engine


def create_managed_async_engine(
    source: str | URL | AsyncEngine, options: Mapping[str, object]
) -> tuple[AsyncEngine, bool]:
    if isinstance(source, AsyncEngine):
        if options:
            raise TypeError("Engine options require a URL, not an existing engine.")
        return source, False
    engine = create_async_engine(source, **options)
    enable_exceptions(engine)
    return engine, True


async def dispose_async_engine(engine: AsyncEngine) -> None:
    disposal = create_task(engine.dispose())
    try:
        await shield(disposal)
    except CancelledError:
        await shield(disposal)
        raise


@asynccontextmanager
async def open_async_engine(
    source: str | URL | AsyncEngine, /, **options: object
) -> AsyncGenerator[AsyncEngine]:
    """Dispose an async engine created from a URL, or borrow an existing engine."""
    engine, owned = create_managed_async_engine(source, options)
    try:
        yield engine
    finally:
        if owned:
            await dispose_async_engine(engine)
