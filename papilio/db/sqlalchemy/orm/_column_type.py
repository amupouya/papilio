from collections.abc import Callable
from typing import Any, Literal, cast, overload

from ._native import Mapped, mapped_column, types


class ColumnType[T]:
    """Declare columns with a native type and its constructor keywords."""

    def __init__(
        self, constructor: Callable[..., types.TypeEngine[T]], *type_keywords: str
    ) -> None:
        self._constructor = constructor
        self._type_keywords = type_keywords

    @overload
    def __call__(
        self, *type_args: object, nullable: Literal[False] = False, **options: Any
    ) -> Mapped[T]: ...

    @overload
    def __call__(
        self, *type_args: object, nullable: bool, **options: Any
    ) -> Mapped[T | None]: ...

    def __call__(
        self, *type_args: object, nullable: bool = False, **options: Any
    ) -> Mapped[T | None]:
        type_args_by_name = {
            name: options.pop(name) for name in self._type_keywords if name in options
        }
        data_type = self._constructor(*type_args, **type_args_by_name)
        column = mapped_column(data_type, nullable=nullable, **options)
        return cast(Mapped[T | None], column)
