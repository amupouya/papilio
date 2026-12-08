from asyncio import CancelledError, create_task, shield
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Unpack

from .._internal._exceptions import enable_exceptions
from ._native import URL, AsyncEngine, create_async_engine
from ._options import EngineOptions


def create_managed_async_engine(
    source: str | URL | AsyncEngine, options: EngineOptions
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
    source: str | URL | AsyncEngine, /, **options: Unpack[EngineOptions]
) -> AsyncGenerator[AsyncEngine]:
    """Dispose an async engine created from a URL, or borrow an existing engine."""
    engine, owned = create_managed_async_engine(source, options)
    try:
        yield engine
    finally:
        if owned:
            await dispose_async_engine(engine)
