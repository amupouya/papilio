from collections.abc import Sequence
from typing import Protocol

try:
    from anyio import CancelScope
    from tortoise.backends.base.client import BaseDBAsyncClient as DBClient
    from tortoise.config import TortoiseConfig
    from tortoise.context import TortoiseContext, get_current_context
    from tortoise.exceptions import ConfigurationError
except ModuleNotFoundError as error:
    if error.name not in {"anyio", "tortoise"}:
        raise
    raise ModuleNotFoundError(
        "Install papilio-db[tortoise] to use the Tortoise integration.",
        name=error.name,
    ) from error


class SQLClient[T](Protocol):
    async def execute_query(
        self, query: str, values: list[object] | None = None
    ) -> tuple[int, Sequence[dict[str, T]]]: ...

    async def execute_query_dict(
        self, query: str, values: list[object] | None = None
    ) -> list[dict[str, T]]: ...


__all__ = [
    "CancelScope",
    "ConfigurationError",
    "DBClient",
    "SQLClient",
    "TortoiseConfig",
    "TortoiseContext",
    "get_current_context",
]
