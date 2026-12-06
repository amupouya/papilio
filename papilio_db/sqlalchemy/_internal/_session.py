from datetime import datetime
from typing import TypedDict

from ..engine._native import AsyncSession as NativeAsyncSession
from ._native import current_timestamp, literal, select

_PING = select(literal(1))
_NOW = select(current_timestamp())


class SessionOptions(TypedDict, total=False):
    """Options for the application's async session factory."""

    autoflush: bool
    autobegin: bool
    expire_on_commit: bool
    close_resets_only: bool
    info: dict[str, object]


class AsyncSession(NativeAsyncSession):
    """A native async session with database health and time queries."""

    async def ping(self) -> bool:
        """Check that the database responds through this session."""
        value = await self.scalar(_PING)
        return value == 1

    async def now(self) -> datetime:
        """Read the database's current timestamp through this session."""
        result = await self.execute(_NOW)
        return result.scalar_one()
