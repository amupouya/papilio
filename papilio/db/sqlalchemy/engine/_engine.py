from types import TracebackType
from typing import Self, TypedDict

from ._lifecycle import create_managed_async_engine, dispose_async_engine
from ._native import URL, AsyncEngine, AsyncSession, async_sessionmaker


class SessionOptions(TypedDict, total=False):
    """Options for the native session factory owned by a database."""

    autoflush: bool
    autobegin: bool
    expire_on_commit: bool
    close_resets_only: bool
    info: dict[str, object]


class Engine:
    """An async engine and session factory for one application database."""

    def __init__(
        self,
        source: str | URL | AsyncEngine,
        /,
        *,
        session_options: SessionOptions | None = None,
        **engine_options: object,
    ) -> None:
        engine, self._owns_engine = create_managed_async_engine(source, engine_options)
        self._native = engine
        options: SessionOptions = {"expire_on_commit": False}
        if session_options is not None:
            options.update(session_options)
        self.session_factory = async_sessionmaker(engine, **options)

    @property
    def native(self) -> AsyncEngine:
        """Return the SQLAlchemy engine bound to this session factory."""
        return self._native

    def session(self) -> AsyncSession:
        """Create a session for use as an async context manager."""
        return self.session_factory()

    async def close(self) -> None:
        """Dispose the engine if this database created it."""
        if self._owns_engine:
            await dispose_async_engine(self._native)

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        await self.close()
