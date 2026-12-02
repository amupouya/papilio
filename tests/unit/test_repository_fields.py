"""Public field options work with native repository writes and SQL names."""

import os
from types import SimpleNamespace

import pytest
from sqlalchemy import event, select
from sqlalchemy.exc import IntegrityError

from papilio.infra.db.connection import DBConnection
from papilio.infra.db.models import IdModel
from papilio.infra.db.repos.mariadb import (
    MariaDBIdRepo,
)
from papilio.infra.db.repos.mysql import (
    MySQLIdRepo,
)
from papilio.infra.db.repos.postgresql import (
    PGIdRepo,
)
from papilio.infra.db.repos.sqlite import (
    SQLiteIdRepo,
)
from papilio.infra.db.schema.fields import CharField, IntField, JSONField
from papilio.infra.db.uow import (
    MariaDBUnitOfWork,
    MySQLUnitOfWork,
    PGUnitOfWork,
    SQLiteUnitOfWork,
)


class FieldMapping(IdModel, table=True):
    code: str = CharField(40, unique=True, db_column="external_code")
    amount: int = IntField(default=0, db_column="stored_amount")
    payload: dict | None = JSONField(
        default_factory=dict,
        db_column="stored_payload",
    )
    sql_payload: dict | None = JSONField(
        default=None,
        nullable=True,
        none_as_null=True,
    )


@pytest.fixture(
    params=[
        ("sqlite", SQLiteUnitOfWork, SQLiteIdRepo),
        ("mysql-orm", MySQLUnitOfWork, MySQLIdRepo),
        ("postgresql", PGUnitOfWork, PGIdRepo),
        ("mysql", MySQLUnitOfWork, MySQLIdRepo),
        ("mariadb", MariaDBUnitOfWork, MariaDBIdRepo),
    ]
)
async def field_store(request, tmp_path):
    backend, unit_type, repo_type = request.param
    dsn = (
        f"sqlite+aiosqlite:///{tmp_path}/fields.db"
        if backend in ("sqlite", "mysql-orm")
        else os.getenv(f"PAPILIO_TEST_{backend.upper()}")
    )
    if not dsn:
        pytest.skip(
            f"Set PAPILIO_TEST_{backend.upper()} for live backend tests"
        )

    class Repo(repo_type[FieldMapping]):
        model = FieldMapping

    db = DBConnection(dsn, 1, 0, 5, 1800, uow_factory=unit_type)
    created = False
    try:
        async with db.engine.begin() as connection:
            await connection.run_sync(FieldMapping.__table__.create)
            created = True
        async with db.uow() as unit:
            yield SimpleNamespace(backend=backend, repo=Repo(unit), unit=unit)
    finally:
        if created:
            async with db.engine.begin() as connection:
                await connection.run_sync(FieldMapping.__table__.drop)
        await db.dispose()


async def test_create_preserves_json_null_and_sql_null(field_store):
    repo, unit = field_store.repo, field_store.unit
    await repo.create(FieldMapping(code="one", payload=None, sql_payload=None))
    data = [
        FieldMapping(code="two", payload=None, sql_payload=None),
        FieldMapping(code="three", payload={"ok": True}, sql_payload=None),
    ]
    columns = FieldMapping.__table__.c
    if field_store.backend in ("mysql", "mysql-orm"):
        assert (
            await repo.bulk_insert(
                data,
                insert_columns={
                    "code": columns.external_code,
                    "payload": columns.stored_payload,
                    "sql_payload": columns.sql_payload,
                },
            )
            == 2
        )
    else:
        await repo.bulk_create(data)
    stmt = select(
        columns.external_code,
        columns.stored_payload.is_(None),
        columns.sql_payload.is_(None),
    ).order_by(columns.external_code)
    assert (await unit.execute(stmt)).all() == [
        ("one", False, True),
        ("three", False, True),
        ("two", False, True),
    ]


async def test_upserts_and_batch_updates_use_explicit_field_names(field_store):
    if field_store.backend == "mysql-orm":
        pytest.skip("Only the ORM create path runs on SQLite for MySQL")
    repo, unit = field_store.repo, field_store.unit
    columns = FieldMapping.__table__.c
    options = {"update_columns": [columns.stored_amount]}
    if field_store.backend in ("sqlite", "postgresql"):
        options["conflict_columns"] = [columns.external_code]
    await repo.upsert(FieldMapping(code="a", amount=1), **options)
    await repo.bulk_upsert(
        [
            FieldMapping(code="a", amount=2),
            FieldMapping(code="b", amount=3),
        ],
        insert_columns={
            "code": columns.external_code,
            "amount": columns.stored_amount,
        },
        **options,
    )
    stmt = select(columns.external_code, columns.stored_amount).order_by(
        columns.external_code
    )
    assert (await unit.execute(stmt)).all() == [("a", 2), ("b", 3)]
    stmt = select(columns.id).where(columns.external_code == "a")
    id = (await unit.execute(stmt)).scalar_one()
    if field_store.backend == "postgresql":
        await repo.bulk_update(
            [{"id": id, "stored_amount": 7}],
            key_columns=[columns.id],
            update_columns=[columns.stored_amount],
        )
    else:
        await repo.bulk_update(
            [FieldMapping.patch(id=id, amount=7)],
            update_columns={"amount": columns.stored_amount},
        )
    stmt = select(columns.stored_amount).where(columns.id == id)
    assert (await unit.execute(stmt)).scalar_one() == 7


async def test_mysql_bulk_insert_uses_column_mapping_and_rolls_back(
    field_store,
):
    if field_store.backend not in ("mysql", "mysql-orm"):
        pytest.skip("MySQL count-returning INSERT")
    repo, unit = field_store.repo, field_store.unit
    columns = FieldMapping.__table__.c
    selected = {
        "code": columns.external_code,
        "amount": columns.stored_amount,
        "payload": columns.stored_payload,
        "sql_payload": columns.sql_payload,
    }
    statements = []

    def capture(conn, cursor, statement, parameters, context, many):
        statements.append(context.isinsert)

    engine = unit.connection.engine.sync_engine
    event.listen(engine, "before_cursor_execute", capture)
    try:
        count = await repo.bulk_insert(
            [
                FieldMapping(
                    code="one", amount=1, payload=None, sql_payload=None
                ),
                FieldMapping(
                    code="two",
                    amount=2,
                    payload={"ok": True},
                    sql_payload={"ok": False},
                ),
            ],
            insert_columns=selected,
        )
    finally:
        event.remove(engine, "before_cursor_execute", capture)
    assert count == 2
    assert statements == [True]
    assert not unit.session.identity_map
    stmt = select(
        columns.external_code,
        columns.stored_amount,
        columns.stored_payload,
        columns.sql_payload,
    ).order_by(columns.external_code)
    assert (await unit.execute(stmt)).all() == [
        ("one", 1, None, None),
        ("two", 2, {"ok": True}, {"ok": False}),
    ]
    # Failed batches raise instead of reporting their input length as success.
    with pytest.raises(IntegrityError):
        await repo.bulk_insert(
            [FieldMapping(code="one"), FieldMapping(code="three")],
            insert_columns={"code": columns.external_code},
        )
    await unit.rollback()
    assert (await unit.execute(stmt)).all() == []
