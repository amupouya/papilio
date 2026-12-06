from collections.abc import Callable
from typing import Any, Literal, cast, overload

from ._native import Mapped, mapped_column, schema, types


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
        constructor_args: list[object] = []
        foreign_keys: list[schema.ForeignKey] = []
        for arg in type_args:
            if isinstance(arg, schema.ForeignKey):
                foreign_keys.append(arg)
            else:
                constructor_args.append(arg)

        type_args_by_name = {
            name: options.pop(name) for name in self._type_keywords if name in options
        }
        data_type = self._constructor(*constructor_args, **type_args_by_name)
        column = mapped_column(data_type, *foreign_keys, nullable=nullable, **options)
        return cast(Mapped[T | None], column)
