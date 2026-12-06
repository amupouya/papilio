from collections.abc import AsyncGenerator, Iterable, Mapping
from contextlib import asynccontextmanager
from types import ModuleType
from typing import Any

from ._native import CancelScope, TortoiseConfig, TortoiseContext


@asynccontextmanager
async def open_context(
    config: dict[str, Any] | TortoiseConfig | None = None,
    *,
    db_url: str | None = None,
    modules: Mapping[str, Iterable[str | ModuleType]] | None = None,
) -> AsyncGenerator[TortoiseContext]:
    """Initialize a native context and close its connections on exit."""
    app_modules: dict[str, Iterable[str | ModuleType]] | None = None
    if modules is not None:
        app_modules = {
            label: [
                module if isinstance(module, str) else module.__name__
                for module in sources
            ]
            for label, sources in modules.items()
        }
    with CancelScope() as lifetime:
        async with TortoiseContext() as context:
            try:
                await context.init(config, db_url=db_url, modules=app_modules)
                yield context
            finally:
                # The native context must close and reset its token in this task.
                lifetime.shield = True
