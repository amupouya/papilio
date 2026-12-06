from asyncio import current_task
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from ._native import AsyncContainer, CancelScope, Scope


class SessionHandler:
    """Receive the current container when Dishka constructs a handler."""

    def __init__(self, container: AsyncContainer) -> None:
        self._session_container = container
        self._request_task = (
            current_task() if container.scope is Scope.REQUEST else None
        )

    @asynccontextmanager
    async def session_request(self) -> AsyncGenerator[AsyncContainer]:
        """Join a request or open one for an application-scoped service."""
        container = self._session_container
        if container.scope is Scope.REQUEST:
            if self._request_task is not current_task():
                raise RuntimeError(
                    "Resolve the handler in a separate request for this task."
                )
            yield container
            return

        request = await container(scope=Scope.REQUEST).__aenter__()
        error: BaseException | None = None
        try:
            yield request
        except BaseException as exc:
            error = exc
            raise
        finally:
            with CancelScope(shield=True):
                await request.close(exception=error)
