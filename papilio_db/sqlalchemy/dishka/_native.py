try:
    from anyio import CancelScope
    from dishka import (
        AsyncContainer,
        FromDishka,
        Provider,
        Scope,
        make_async_container,
        provide,  # pyright: ignore[reportUnknownVariableType]
    )
    from dishka.exceptions import NoFactoryError
    from dishka.integrations.base import default_parse_dependency
except ModuleNotFoundError as error:
    if error.name not in {"anyio", "dishka"}:
        raise
    raise ModuleNotFoundError(
        "Install papilio-db[sqlalchemy-dishka] to use the database provider.",
        name=error.name,
    ) from error

__all__ = [
    "AsyncContainer",
    "CancelScope",
    "FromDishka",
    "NoFactoryError",
    "Provider",
    "Scope",
    "default_parse_dependency",
    "make_async_container",
    "provide",
]
