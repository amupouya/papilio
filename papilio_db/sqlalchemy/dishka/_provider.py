from collections.abc import AsyncIterator
from typing import Unpack

from ..engine import (
    URL,
    AsyncEngine,
    AsyncSession,
    Engine,
    EngineOptions,
    SessionOptions,
    async_sessionmaker,
)
from ._native import (
    Provider,
    Scope,
    provide,  # pyright: ignore[reportUnknownVariableType]
)


class EngineProvider(Provider):
    """Provide one engine per application and one session per request."""

    def __init__(
        self,
        source: str | URL | AsyncEngine,
        /,
        *,
        component: str | None = None,
        session_options: SessionOptions | None = None,
        **engine_options: Unpack[EngineOptions],
    ) -> None:
        super().__init__(component=component)
        self._source = source
        self._session_options = session_options
        self._engine_options = engine_options

    @provide(scope=Scope.APP)
    async def engine(self) -> AsyncIterator[Engine]:
        engine = Engine(
            self._source,
            session_options=self._session_options,
            **self._engine_options,
        )
        async with engine:
            yield engine

    @provide(scope=Scope.APP)
    def native_engine(self, engine: Engine) -> AsyncEngine:
        return engine.native

    @provide(scope=Scope.APP)
    def session_factory(self, engine: Engine) -> async_sessionmaker[AsyncSession]:
        return engine.session_factory

    @provide(scope=Scope.REQUEST)
    async def session(
        self, session_factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[AsyncSession]:
        async with session_factory() as session:
            yield session
