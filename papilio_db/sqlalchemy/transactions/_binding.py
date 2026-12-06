from asyncio import Task, current_task
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar

from ..engine._native import AsyncSession

_current_session = ContextVar[tuple[Task[object] | None, AsyncSession] | None](
    "papilio_current_session", default=None
)


def current_session() -> AsyncSession:
    """Return the database session bound to the current task."""
    binding = _current_session.get()
    if binding is None:
        raise RuntimeError("Bind a database session with use_session or @session.")
    owner, session = binding
    if owner is not current_task():
        raise RuntimeError("Open a separate database session for this task.")
    return session


@contextmanager
def use_session(session: AsyncSession | None) -> Generator[None]:
    """Bind a session, or suspend the current binding with None."""
    task = current_task()
    active = _current_session.get()
    if active is not None and active[1] is session and active[0] is not task:
        raise RuntimeError("Open a separate database session for this task.")
    token = _current_session.set((task, session) if session is not None else None)
    try:
        yield
    finally:
        _current_session.reset(token)
