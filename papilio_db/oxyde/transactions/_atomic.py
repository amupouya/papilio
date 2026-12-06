from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import timedelta

from ._native import AsyncTransaction, CancelScope, get_active_transaction
from ._native import atomic as native_atomic


@asynccontextmanager
async def atomic(
    *, using: str | None = None, timeout: float | timedelta | None = None
) -> AsyncGenerator[AsyncTransaction]:
    """Begin a native transaction or join the one active in this task."""
    current = (
        get_active_transaction() if using is None else get_active_transaction(using)
    )
    if current is not None:
        yield current
        return

    async with begin_nested(using=using, timeout=timeout) as transaction:
        yield transaction


@asynccontextmanager
async def begin_nested(
    *, using: str | None = None, timeout: float | timedelta | None = None
) -> AsyncGenerator[AsyncTransaction]:
    """Open a savepoint inside an active transaction, or start a transaction."""
    manager = (
        native_atomic(timeout=timeout)
        if using is None
        else native_atomic(using=using, timeout=timeout)
    )
    with CancelScope() as lifetime:
        async with manager as scope:
            try:
                yield scope.transaction
            finally:
                lifetime.shield = True
