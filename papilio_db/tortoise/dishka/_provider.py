from ..context import TortoiseContext
from ._native import Provider, Scope


class ContextProvider(Provider):
    """Share the context already opened by the application."""

    def __init__(
        self, context: TortoiseContext, /, *, component: str | None = None
    ) -> None:
        super().__init__(component=component)
        self._context = context
        self.provide(self.context, scope=Scope.APP)

    def context(self) -> TortoiseContext:
        return self._context
