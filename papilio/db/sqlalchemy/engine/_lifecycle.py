from asyncio import CancelledError, create_task, shield
from collections.abc import AsyncGenerator, Generator, Mapping
from contextlib import asynccontextmanager, contextmanager

from ._native import URL, AsyncEngine, SyncEngine, create_async_engine, create_engine


def create_managed_async_engine(
    source: str | URL | AsyncEngine, options: Mapping[str, object]
) -> tuple[AsyncEngine, bool]:
    if isinstance(source, AsyncEngine):
        if options:
            raise TypeError("Engine options require a URL, not an existing engine.")
        return source, False
    return create_async_engine(source, **options), True


async def dispose_async_engine(engine: AsyncEngine) -> None:
    disposal = create_task(engine.dispose())
    try:
        await shield(disposal)
    except CancelledError:
        await shield(disposal)
        raise


@contextmanager
def open_engine(
    source: str | URL | SyncEngine, /, **options: object
) -> Generator[SyncEngine]:
    """Dispose an engine created from a URL, or borrow an existing engine."""
    if isinstance(source, SyncEngine):
        if options:
            raise TypeError("Engine options require a URL, not an existing engine.")
        yield source
        return

    engine = create_engine(source, **options)
    try:
        yield engine
    finally:
        engine.dispose()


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
