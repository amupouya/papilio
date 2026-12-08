from collections.abc import Callable, Mapping
from typing import Any, Literal

from typing_extensions import TypedDict

from ._native import ColumnElement, ExecutionContext, TextClause, schema

type _Default[T] = (
    T | Callable[[], T] | Callable[[ExecutionContext], T] | ColumnElement[Any]
)
type _ServerDefault = str | TextClause | ColumnElement[Any] | schema.FetchedValue | None


class ColumnMetadata(TypedDict, total=False):
    """Column options independent of value generation."""

    primary_key: bool | None
    index: bool | None
    unique: bool | None
    name: str | None
    key: str | None
    comment: str | None
    doc: str | None
    info: dict[Any, Any] | None


class ColumnOptions[T](ColumnMetadata, total=False, extra_items=object):
    """Options shared by the typed column helpers."""

    default: _Default[T]
    insert_default: _Default[T]
    onupdate: _Default[T] | None
    server_default: _ServerDefault
    server_onupdate: _ServerDefault
    autoincrement: bool | Literal["auto", "ignore_fk"]

    init: bool
    repr: bool
    default_factory: Callable[[], T]
    compare: bool
    kw_only: bool
    hash: bool | None
    deferred: bool
    deferred_group: str | None
    deferred_raiseload: bool | None
    use_existing_column: bool
    active_history: bool
    quote: bool | None
    system: bool
    sort_order: int
    dataclass_metadata: Mapping[object, object] | None
