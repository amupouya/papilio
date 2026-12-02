"""Public persistence conventions as used by a generated application."""

from datetime import datetime

import pytest
from sqlalchemy import UniqueConstraint, create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlmodel import SQLModel

from papilio.infra.db.models import Record
from papilio.infra.db.repos.postgresql import PGIdRepo
from papilio.infra.db.schema.fields import CharField, TimestampField


def test_single_model_owns_mapping_and_patch():
    class RefreshUse(Record, table=True):
        __tablename__ = "tbl_identity_refresh_uses"
        __table_args__ = (
            UniqueConstraint("audience", "token_id", name="uq_refresh_use"),
        )

        audience: str = CharField(255)
        token_id: str = CharField(255)
        expires_at: datetime = TimestampField(index=True)

    class Uses(PGIdRepo[RefreshUse]):
        model = RefreshUse

    engine = create_engine("sqlite://")
    try:
        table = RefreshUse.__table__
        assert Uses.model is RefreshUse
        table.create(engine)
        schema = inspect(engine)
        assert schema.get_indexes(table.name)[0]["column_names"] == [
            "expires_at"
        ]
        (unique,) = schema.get_unique_constraints(table.name)
        assert unique["name"] == "uq_refresh_use"
        assert unique["column_names"] == ["audience", "token_id"]
        assert RefreshUse.patch(audience="panel").to_changes() == {
            "audience": "panel"
        }
        row = dict(
            audience="panel", token_id="one", expires_at=datetime(2030, 1, 1)
        )
        with Session(engine) as session:
            session.add(RefreshUse.model_validate(dict(row, id=1)))
            session.commit()
            assert session.get(RefreshUse, 1).token_id == "one"
            session.add(RefreshUse.model_validate(dict(row, id=2)))
            with pytest.raises(IntegrityError):
                session.commit()
    finally:
        engine.dispose()
        SQLModel.metadata.remove(RefreshUse.__table__)
