from asyncio import run
from collections.abc import Sequence
from typing import Any

from ..._internal.discovery import DiscoverySource
from ..engine._lifecycle import dispose_async_engine
from ..engine._native import NullPool
from ._discovery import migration_metadata
from ._native import URL, Connection, MetaData, async_engine_from_config, context
from .dialects import configure_dialect


def _migrate(**options: Any) -> None:
    context.configure(**options)
    with context.begin_transaction():
        context.run_migrations()


def _online(connection: Connection, options: dict[str, Any]) -> None:
    configure_dialect(connection, options)
    _migrate(connection=connection, **options)


async def _connect(settings: dict[str, Any], options: dict[str, Any]) -> None:
    engine = async_engine_from_config(
        settings, prefix="sqlalchemy.", poolclass=NullPool
    )
    try:
        async with engine.connect() as connection:
            await connection.run_sync(_online, options)
    finally:
        await dispose_async_engine(engine)


def run_migrations(
    target_metadata: MetaData | Sequence[MetaData] | None = None,
    *,
    url: str | URL | None = None,
    discover: DiscoverySource | Sequence[DiscoverySource] = (),
    **options: Any,
) -> None:
    """Run the active Alembic command from an application's env.py."""
    config = context.config
    options["target_metadata"] = migration_metadata(target_metadata, discover)

    if context.is_offline_mode():
        options.setdefault("literal_binds", True)
        options.setdefault("dialect_opts", {"paramstyle": "named"})
        offline_url = (
            url if url is not None else config.get_main_option("sqlalchemy.url")
        )
        _migrate(url=offline_url, **options)
        return

    connection = config.attributes.get("connection")
    if connection is not None:
        _online(connection, options)
        return

    settings: dict[str, Any] = config.get_section(config.config_ini_section, {})
    if url is not None:
        settings["sqlalchemy.url"] = url
    run(_connect(settings, options))
