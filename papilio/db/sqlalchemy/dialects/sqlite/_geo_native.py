from typing import TYPE_CHECKING

from sqlalchemy import event
from sqlalchemy.engine import AdaptedConnection
from sqlalchemy.pool import ConnectionPoolEntry

if TYPE_CHECKING:
    from aiosqlite import Connection as Connection

__all__ = ["AdaptedConnection", "ConnectionPoolEntry", "event"]
