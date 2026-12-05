from collections.abc import Callable
from typing import Any, Literal, TypedDict

from ._native import ColumnElement, ExecutionContext, TextClause, schema

type _Default[T] = (
    T | Callable[[], T] | Callable[[ExecutionContext], T] | ColumnElement[Any]
)
type _ServerDefault = str | TextClause | ColumnElement[Any] | schema.FetchedValue | None


class ColumnMetadata(TypedDict, total=False):
    """Column options independent of value generation."""

    primary_key: bool
    index: bool
    unique: bool
    name: str
    key: str
    comment: str
    doc: str
    info: dict[str, object]


class ColumnOptions[T](ColumnMetadata, total=False):
    """Options shared by the typed column helpers."""

    default: _Default[T]
    insert_default: _Default[T]
    onupdate: _Default[T]
    server_default: _ServerDefault
    server_onupdate: _ServerDefault
    autoincrement: bool | Literal["auto", "ignore_fk"]
