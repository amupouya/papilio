"""Typed repository dependencies and native Dishka database scopes."""

import importlib
import inspect
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock

import pytest
from dishka import Provider, Scope, make_async_container, provide
from dishka.exceptions import GraphMissingFactoryError, NoFactoryError
from sqlmodel import Field

from papilio.infra.db.connection import DBConnection
from papilio.infra.db.models import Model
from papilio.infra.db.repos import base
from papilio.infra.db.repos.contracts import base as common
from papilio.infra.db.repos.contracts.base import RepoContract
from papilio.infra.db.repos.contracts.sqlite import (
    SQLiteRepoContract,
)
from papilio.infra.db.repos.postgresql import (
    PGRepo,
)
from papilio.infra.db.repos.sqlite import (
    SQLiteRepo,
)
from papilio.infra.db.transaction import transaction
from papilio.infra.db.uow import SQLiteUnitOfWork, UnitOfWork


class Binding(Model, table=True):
    key: int = Field(primary_key=True)


class BindingRepo(SQLiteRepo[Binding]):
    model = Binding


class BindingProvider(Provider):
    repository = provide(
        BindingRepo,
        provides=SQLiteRepoContract[Binding],
        scope=Scope.REQUEST,
    )


@pytest.mark.parametrize(
    "backend,prefix",
    [
        ("postgresql", "PG"),
        ("mysql", "MySQL"),
        ("mariadb", "MariaDB"),
        ("sqlite", "SQLite"),
        ("oracle", "Oracle"),
        ("mssql", "MSSQL"),
    ],
)
@pytest.mark.parametrize("shape", ["", "Id", "Timed", "Record"])
def test_each_implementation_fulfills_its_own_contract(backend, prefix, shape):
    contracts = importlib.import_module(
        f"papilio.infra.db.repos.contracts.{backend}"
    )
    implementations = importlib.import_module(
        f"papilio.infra.db.repos.{backend}"
    )
    units = importlib.import_module("papilio.infra.db.uow")
    name = f"{prefix}{shape}Repo"
    contract = getattr(contracts, name + "Contract")
    implementation = getattr(implementations, name)
    assert inspect.isabstract(contract)
    assert not inspect.isabstract(implementation)
    assert issubclass(implementation, contract)
    assert issubclass(contract, RepoContract)
    assert issubclass(implementation, getattr(base, shape + "Repo"))
    assert hasattr(contract, "bulk_create") is (backend != "mysql")
    assert hasattr(implementation, "bulk_create") is (backend != "mysql")
    assert hasattr(contract, "bulk_insert") is (backend == "mysql")
    signature = inspect.signature(implementation.__init__)
    assert signature.parameters["uow"].annotation is getattr(
        units, prefix + "UnitOfWork"
    )
    assert not hasattr(implementation, "validate")
    if backend in ("oracle", "mssql"):
        assert not hasattr(contract, "upsert")
        assert not hasattr(contract, "bulk_upsert")
        assert not hasattr(contract, "_upsert_stmt")
        assert not hasattr(contract, "_bulk_upsert_stmt")


@pytest.mark.parametrize("shape", ["", "Id", "Timed", "Record"])
def test_common_base_has_no_native_write_obligations(shape):
    implementation = getattr(base, shape + "Repo")
    contract = getattr(common, shape + "RepoContract")
    assert not inspect.isabstract(implementation)
    for name in (
        "create",
        "bulk_create",
        "bulk_insert",
        "update",
        "bulk_update",
        "remove",
        "remove_by_id",
        "remove_by_ids",
        "upsert",
        "bulk_upsert",
        "_upsert_stmt",
        "_bulk_upsert_stmt",
        "_bulk_insert_stmt",
        "_bulk_update_stmt",
        "_values_grid",
    ):
        assert not hasattr(contract, name)
        assert not hasattr(implementation, name)


async def test_shared_base_reads_without_implementing_writes(databases):
    class ReadRepo(base.Repo[Binding, SQLiteUnitOfWork]):
        model = Binding

    async with databases[0].uow() as unit, transaction(unit):
        await BindingRepo(unit).create(Binding(key=4))
        reader = ReadRepo(unit)
        assert reader.uow is unit
        assert [row.key for row in await reader.get_all()] == [4]
        assert [row.key async for row in reader.get_all_stream(1)] == [4]


def test_incomplete_contract_cannot_be_instantiated():
    class Incomplete(SQLiteRepoContract[Binding]):
        model = Binding

    with pytest.raises(TypeError, match="abstract"):
        Incomplete()


@pytest.fixture
async def databases(tmp_path):
    connections = [
        DBConnection(
            f"sqlite+aiosqlite:///{tmp_path}/{name}.db",
            2,
            0,
            5,
            1800,
            uow_factory=SQLiteUnitOfWork,
        )
        for name in ("main", "reporting")
    ]
    try:
        for database in connections:
            async with database.engine.begin() as connection:
                await connection.run_sync(Binding.__table__.create)
        yield connections
    finally:
        for database in connections:
            await database.dispose()


def connection_provider(database, component):
    class ConnectionProvider(Provider):
        @provide(scope=Scope.APP)
        async def connection(
            self,
        ) -> AsyncIterator[DBConnection[SQLiteUnitOfWork]]:
            try:
                yield database
            finally:
                await database.dispose()

        @provide(scope=Scope.REQUEST)
        async def uow(
            self, connection: DBConnection[SQLiteUnitOfWork]
        ) -> AsyncIterator[SQLiteUnitOfWork]:
            async with connection.uow() as unit:
                yield unit

    return ConnectionProvider(component=component)


async def test_named_bindings_share_only_their_own_session(
    databases, monkeypatch
):
    providers = []
    for name, database in zip(("main", "reporting"), databases, strict=True):
        providers.extend(
            (
                connection_provider(database, name),
                BindingProvider(component=name),
            )
        )
    container = make_async_container(*providers)
    try:
        async with container(scope=Scope.REQUEST) as scope:
            main = await scope.get(
                SQLiteRepoContract[Binding], component="main"
            )
            reporting = await scope.get(
                SQLiteRepoContract[Binding], component="reporting"
            )
            main_unit = await scope.get(SQLiteUnitOfWork, component="main")
            reporting_unit = await scope.get(
                SQLiteUnitOfWork, component="reporting"
            )
            assert main.uow.session is main_unit.session
            assert reporting.uow.session is reporting_unit.session
            assert main.uow.session is not reporting.uow.session
            assert main.uow.session.bind is databases[0].engine
            assert reporting.uow.session.bind is databases[1].engine
            close_main = AsyncMock(wraps=main.uow.session.close)
            close_reporting = AsyncMock(wraps=reporting.uow.session.close)
            monkeypatch.setattr(main.uow.session, "close", close_main)
            monkeypatch.setattr(
                reporting.uow.session, "close", close_reporting
            )
            with pytest.raises(NoFactoryError):
                await scope.get(SQLiteRepoContract[Binding])

            # Reporting was resolved last; explicitly select main for commit.
            assert UnitOfWork.current() is reporting_unit
            async with transaction(main_unit):
                assert UnitOfWork.current() is main_unit
                await main.create(Binding(key=1))
                async with transaction():
                    assert UnitOfWork.current() is main_unit
            assert UnitOfWork.current() is reporting_unit
            await reporting.create(Binding(key=2))

        close_main.assert_awaited_once()
        close_reporting.assert_awaited_once()
        assert UnitOfWork.current() is None
        async with container(scope=Scope.REQUEST) as scope:
            main = await scope.get(
                SQLiteRepoContract[Binding], component="main"
            )
            reporting = await scope.get(
                SQLiteRepoContract[Binding], component="reporting"
            )
            assert [row.key for row in await main.get_all()] == [1]
            assert await reporting.get_all() == []
    finally:
        await container.close()


async def test_wrong_backend_fails_when_building_container(databases):
    class WrongRepo(PGRepo[Binding]):
        model = Binding

    class WrongProvider(Provider):
        repository = provide(WrongRepo, scope=Scope.REQUEST)

    # No custom validation: PGUnitOfWork has no registered factory.
    with pytest.raises(GraphMissingFactoryError, match="PGUnitOfWork"):
        make_async_container(
            connection_provider(databases[0], ""), WrongProvider()
        )
