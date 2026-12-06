try:
    from sqlalchemy import event
    from sqlalchemy.engine import URL, make_url
    from sqlalchemy.ext.asyncio import (
        AsyncConnection,
        AsyncEngine,
        AsyncSession,
        async_sessionmaker,
        create_async_engine,
        create_async_pool_from_url,
    )
    from sqlalchemy.pool import (
        AssertionPool,
        AsyncAdaptedQueuePool,
        NullPool,
        Pool,
        StaticPool,
    )
except ModuleNotFoundError as error:
    if error.name != "sqlalchemy":
        raise
    raise ModuleNotFoundError(
        "Install papilio-db[sqlalchemy] to use the SQLAlchemy integration.",
        name=error.name,
    ) from error

__all__ = [
    "URL",
    "AssertionPool",
    "AsyncAdaptedQueuePool",
    "AsyncConnection",
    "AsyncEngine",
    "AsyncSession",
    "NullPool",
    "Pool",
    "StaticPool",
    "async_sessionmaker",
    "create_async_engine",
    "create_async_pool_from_url",
    "event",
    "make_url",
]
