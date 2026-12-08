from collections.abc import Callable
from typing import Any, Literal, Unpack, cast, overload

from ._native import Mapped, SchemaEventTarget, mapped_column, types
from ._options import ColumnOptions


class ColumnType[T]:
    """Adapt a native type constructor to a mapped column declaration."""

    def __init__(
        self, constructor: Callable[..., types.TypeEngine[T]], *type_keywords: str
    ) -> None:
        self._constructor = constructor
        self._type_keywords = type_keywords

    @overload
    def __call__(
        self,
        *type_args: object,
        nullable: Literal[False] = False,
        **options: Unpack[ColumnOptions[T | None]],
    ) -> Mapped[T]: ...

    @overload
    def __call__(
        self,
        *type_args: object,
        nullable: bool,
        **options: Unpack[ColumnOptions[T | None]],
    ) -> Mapped[T | None]: ...

    def __call__(
        self,
        *type_args: object,
        nullable: bool = False,
        **options: Unpack[ColumnOptions[T | None]],
    ) -> Mapped[T | None]:
        constructor_args: list[object] = []
        constraints: list[SchemaEventTarget] = []
        for arg in type_args:
            # A native enum can be an ARRAY item type and a schema event target.
            if isinstance(arg, SchemaEventTarget) and not isinstance(
                arg, types.TypeEngine
            ):
                constraints.append(arg)
            else:
                constructor_args.append(arg)

        column_options = cast("dict[str, Any]", options)
        type_args_by_name = {
            name: column_options.pop(name)
            for name in self._type_keywords
            if name in column_options
        }
        data_type = self._constructor(*constructor_args, **type_args_by_name)
        column = mapped_column(
            data_type, *constraints, nullable=nullable, **column_options
        )
        return cast(Mapped[T | None], column)
