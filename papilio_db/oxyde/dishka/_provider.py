from ..pool import AsyncDatabase
from ._native import Provider, Scope


class PoolProvider(Provider):
    """Share the native pool already opened by the application."""

    def __init__(self, pool: AsyncDatabase, /, *, component: str | None = None) -> None:
        super().__init__(component=component)
        self._pool = pool
        self.provide(self.pool, scope=Scope.APP)

    def pool(self) -> AsyncDatabase:
        return self._pool
