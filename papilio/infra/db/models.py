"""SQLModel entity schemas and persistence defaults."""

from datetime import datetime
from typing import TYPE_CHECKING, Any, ClassVar, Self

import orjson
from sqlalchemy import Table, func, text
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import declared_attr
from sqlmodel import SQLModel

from papilio.infra.db.schema.fields import (
    IDField,
    TimestampField,
    VersionField,
)
from papilio.utils import dates
from papilio.utils.strings import pluralize, snake_case


class Model(AsyncAttrs, SQLModel):
    """What a row is, and the conversions every entity shares."""

    __table__: ClassVar[Table]

    if TYPE_CHECKING:
        __tablename__: ClassVar[str]
    else:

        @declared_attr.directive
        def __tablename__(cls) -> str:
            name = snake_case(cls.__name__)
            prefix, separator, word = name.rpartition("_")
            return f"tbl_{prefix}{separator}{pluralize(word)}"

    def to_dict(self, *, exclude_unset: bool = False) -> dict[str, Any]:
        return self.model_dump(exclude_unset=exclude_unset)

    def to_row(self, *, exclude_unset: bool = True) -> dict[str, Any]:
        """Convert the model into a column -> value dict for SQL writes.

        ``exclude_unset`` (default) keeps only the explicitly-set fields, which
        gives correct PATCH semantics on updates and lets defaults fill the
        rest on inserts. Pass ``exclude_unset=False`` for a full dump.
        """
        return self.model_dump(exclude_unset=exclude_unset)

    def to_json(self, *, exclude_unset: bool = False) -> str:
        return self.model_dump_json(exclude_unset=exclude_unset)

    @classmethod
    def patch(cls, **fields: Any) -> Self:
        """Build an unvalidated partial — a patch carries the fields it sets
        and nothing else, so validation of absent fields would be wrong."""
        if cls.model_config.get("table"):
            # SQLModel initializes ORM state on construction of mapped rows.
            return cls(**fields)
        return cls.model_construct(**fields)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Self:
        return cls.model_validate(data)

    @classmethod
    def from_dicts(cls, data: list[dict[str, Any]]) -> list[Self]:
        return [cls.model_validate(item) for item in data]

    @classmethod
    def from_json(cls, raw: str | bytes) -> Self:
        return cls.model_validate_json(raw)

    @classmethod
    def carried(cls, raw: str | bytes) -> Any:
        """Decode a JSON payload without validating it into a model.

        For the raw thing a queue, a cache or a webhook handed you, when you
        want to look at it before deciding what it is. `orjson` parses it —
        the same decoder the logger writes with, and several times faster than
        the stdlib on the payload sizes that actually arrive.
        """
        return orjson.loads(raw)

    @classmethod
    def from_obj(cls, obj: Any) -> Self:
        return cls.model_validate(obj)

    @classmethod
    def from_objs(cls, objs: Any) -> list[Self]:
        return [cls.model_validate(obj) for obj in objs]


class IdModel(Model):
    id: int = IDField()

    def to_row(self, *, exclude_unset: bool = True) -> dict[str, Any]:
        """Return supplied values, retaining an identity assigned by the DB."""
        values = super().to_row(exclude_unset=exclude_unset)
        if self.id is not None:
            values["id"] = self.id
        return values

    def to_changes(self) -> dict[str, Any]:
        """Serialize supplied update fields, excluding the primary key."""
        return self.model_dump(exclude={"id"}, exclude_unset=True)


class TimedModel(Model):
    # nullable on the model, NOT NULL in the table: the database fills both
    # stamps, so a row on its way *in* has neither
    created_at: datetime | None = TimestampField(
        default=None,
        server_default=func.current_timestamp(),
    )
    updated_at: datetime | None = TimestampField(
        default=None,
        server_default=func.current_timestamp(),
        onupdate=dates.utc_now,
    )


class Versioned(Model):
    """A stored version with application-controlled advancement."""

    version_num: int | None = VersionField(
        default=None,
        server_default=text("1"),
    )


class Record(IdModel, TimedModel):
    pass
