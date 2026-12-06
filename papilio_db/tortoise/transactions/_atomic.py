from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from contextvars import ContextVar

from ..context import DBClient, current_db
from ._native import CancelScope, TransactionalDBClient, native_transaction

_active: ContextVar[frozenset[DBClient]] = ContextVar(
    "papilio_tortoise_transactions", default=frozenset()
)


@asynccontextmanager
async def atomic(connection_name: str | None = None) -> AsyncGenerator[DBClient]:
    """Begin a native transaction or join the active Papilio transaction."""
    db = current_db(connection_name)
    if db in _active.get():
        yield db
        return

    async with _open(db.connection_name) as transaction:
        yield transaction


@asynccontextmanager
async def in_transaction(
    connection_name: str | None = None,
) -> AsyncGenerator[TransactionalDBClient]:
    """Use Tortoise's transaction block and its native nesting behavior."""
    db = current_db(connection_name)
    async with _open(db.connection_name) as transaction:
        yield transaction


@asynccontextmanager
async def _open(connection_name: str) -> AsyncGenerator[TransactionalDBClient]:
    with CancelScope() as lifetime:
        async with native_transaction(connection_name) as transaction:
            token = _active.set(_active.get() | {transaction})
            try:
                yield transaction
            finally:
                _active.reset(token)
                lifetime.shield = True
