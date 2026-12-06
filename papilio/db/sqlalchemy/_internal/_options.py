from collections.abc import Mapping
from types import MappingProxyType
from typing import Final, Literal, TypedDict


class ExecutionOptions(TypedDict, total=False):
    """Frequently used native statement and session execution options."""

    autoflush: bool
    populate_existing: bool
    preserve_rowcount: bool
    render_nulls: bool
    synchronize_session: Literal["auto", "evaluate", "fetch", False]
    yield_per: int
    stream_results: bool
    max_row_buffer: int


POPULATE_EXISTING: Final[Mapping[str, object]] = MappingProxyType(
    ExecutionOptions(populate_existing=True)
)
PRESERVE_ROWCOUNT: Final[Mapping[str, object]] = MappingProxyType(
    ExecutionOptions(preserve_rowcount=True)
)
RENDER_NULLS: Final[Mapping[str, object]] = MappingProxyType(
    ExecutionOptions(render_nulls=True)
)
