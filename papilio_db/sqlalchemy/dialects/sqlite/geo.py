from __future__ import annotations

from os import PathLike, fspath
from typing import TYPE_CHECKING

from ...engine import AsyncEngine
from ..geo import Geometry, WKBElement, WKTElement, native
from ._geo_native import AdaptedConnection, ConnectionPoolEntry, event

if TYPE_CHECKING:
    from ._geo_native import Connection

__all__ = ["Geometry", "WKBElement", "WKTElement", "load", "native"]


def load(engine: AsyncEngine, path: str | PathLike[str]) -> None:
    """Load SpatiaLite on new aiosqlite connections before using the engine."""
    if engine.dialect.name != "sqlite" or engine.dialect.driver != "aiosqlite":
        raise ValueError("SpatiaLite async loading requires sqlite+aiosqlite.")
    library = fspath(path)

    async def load_extension(connection: Connection) -> None:
        await connection.enable_load_extension(True)
        try:
            await connection.load_extension(library)
        finally:
            await connection.enable_load_extension(False)

    def connect(connection: AdaptedConnection, _record: ConnectionPoolEntry) -> None:
        connection.run_async(load_extension)

    event.listen(engine.sync_engine, "connect", connect)
