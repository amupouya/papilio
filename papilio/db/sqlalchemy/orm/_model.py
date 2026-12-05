from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar, Self

from ._native import (
    DeclarativeMeta,
    FromClause,
    InstanceState,
    InstrumentationManager,
    Mapper,
)
from ._native import registry as Registry


# A separate declarative hierarchy lets regular SQLAlchemy models keep their
# own instrumentation.
class Model(metaclass=DeclarativeMeta):
    """Declarative base with application-defined columns and keys."""

    class _RowStorage(InstrumentationManager):
        def initialize_instance_dict(
            self, class_: type[Model], instance: Model
        ) -> None:
            instance._papilio_row = {}

        def get_instance_dict(
            self, class_: type[Model], instance: Model
        ) -> dict[str, object]:
            return instance._papilio_row

    __abstract__ = True
    __slots__ = ("_papilio_row", "_default_state", "__dict__", "__weakref__")
    __sa_instrumentation_manager__ = _RowStorage

    registry: ClassVar[Registry] = Registry()
    metadata = registry.metadata

    __mapper__: ClassVar[Mapper[Any]]
    __table__: ClassVar[FromClause]
    _papilio_row: dict[str, object]

    if TYPE_CHECKING:

        def __init__(self, **kwargs: Any) -> None: ...

        def _sa_inspect_type(self) -> Mapper[Self]: ...

        def _sa_inspect_instance(self) -> InstanceState[Self]: ...

    else:
        __init__ = registry.constructor

    def asrow(self) -> dict[str, object]:
        """Return the live dictionary of assigned or loaded mapped values."""
        return self._papilio_row
