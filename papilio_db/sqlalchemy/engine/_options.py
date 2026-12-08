from __future__ import annotations

from collections.abc import Awaitable, Callable, Mapping
from typing import TYPE_CHECKING, Literal

from typing_extensions import TypedDict

if TYPE_CHECKING:
    from sqlalchemy.engine.interfaces import CoreExecuteOptionsParameter, IsolationLevel
    from sqlalchemy.pool import ConnectionPoolEntry, Pool
    from sqlalchemy.pool.base import ResetStyle


class EngineOptions(TypedDict, total=False, extra_items=object):
    """SQLAlchemy engine options, with additional keywords owned by the dialect."""

    async_creator: Callable[[], Awaitable[object]]
    connect_args: Mapping[str, object]
    creator: Callable[[], object] | Callable[[ConnectionPoolEntry], object]
    echo: bool | Literal["debug"] | None
    echo_pool: bool | Literal["debug"] | None
    enable_from_linting: bool
    execution_options: CoreExecuteOptionsParameter
    future: Literal[True]
    hide_parameters: bool
    implicit_returning: bool
    insertmanyvalues_page_size: int
    isolation_level: IsolationLevel
    json_deserializer: Callable[[str], object]
    json_serializer: Callable[..., str]
    label_length: int | None
    logging_name: str
    max_identifier_length: int | None
    max_overflow: int
    module: object
    paramstyle: (
        Literal["qmark", "numeric", "named", "format", "pyformat", "numeric_dollar"]
        | None
    )
    plugins: list[str]
    pool: Pool | None
    poolclass: type[Pool] | None
    pool_logging_name: str
    pool_pre_ping: bool
    pool_recycle: int
    pool_reset_on_return: ResetStyle | Literal["rollback", "commit"] | bool | None
    pool_size: int
    pool_timeout: float
    pool_use_lifo: bool
    query_cache_size: int
    skip_autocommit_rollback: bool
    use_insertmanyvalues: bool
