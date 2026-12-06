from asyncio import CancelledError, create_task, shield
from collections.abc import AsyncGenerator, Coroutine
from contextlib import asynccontextmanager
from typing import Any, TypedDict, Unpack

from anyio import CancelScope

from ._native import AsyncDatabase, PoolSettings, unregister_connection


class PoolOptions(TypedDict, total=False):
    name: str
    settings: PoolSettings | None


async def _finish(operation: Coroutine[Any, Any, None]) -> None:
    # Keep the native operation alive until the Rust pool has settled.
    task = create_task(operation)
    try:
        await shield(task)
    except CancelledError:
        with CancelScope(shield=True):
            await shield(task)
        raise


@asynccontextmanager
async def open_pool(
    url: str, **options: Unpack[PoolOptions]
) -> AsyncGenerator[AsyncDatabase]:
    """Open and close one named Oxyde pool. Reject names already registered."""
    pool = AsyncDatabase(url, auto_register=True, overwrite=False, **options)
    try:
        await _finish(pool.connect())
        yield pool
    finally:
        try:
            await _finish(pool.disconnect())
        finally:
            unregister_connection(pool.name)
