from asyncio import run
from pathlib import Path
from sqlite3 import IntegrityError as NativeIntegrityError
from typing import cast

import pytest
from sqlalchemy import Integer, literal
from sqlalchemy.engine import Dialect
from sqlalchemy.exc import DontWrapMixin, IntegrityError
from sqlalchemy.types import TypeDecorator

from papilio_db.sqlalchemy import Engine, create_async_engine, insert, select
from papilio_db.sqlalchemy.orm import Mapped, Model, col, schema
from papilio_db.sqlalchemy.repos import IdRepo, enable_exceptions, handle_errors
from papilio_db.tools.exceptions import ConflictExc, NoResultExc, PoolTimeoutExc


class Order(Model):
    __tablename__ = "exception_orders"
    __table_args__ = (schema.UniqueConstraint("tenant", "reference", name="order_ref"),)

    id: Mapped[int] = col.Int(primary_key=True)
    tenant: Mapped[int] = col.Int()
    reference: Mapped[str] = col.Text()


class Orders(IdRepo[Order]):
    pass


def test_native_statements_and_repositories_report_the_same_conflict() -> None:
    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine:
            table = cast(schema.Table, Order.__table__)
            async with engine.native.begin() as conn:
                await conn.run_sync(table.create)
            async with engine.session_factory.begin() as db:
                await Orders(db).create(Order(id=1, tenant=3, reference="private"))

            with pytest.raises(ConflictExc) as direct:
                async with engine.session_factory.begin() as db:
                    stmt = insert(Order).values(id=2, tenant=3, reference="private")
                    await db.execute(stmt)

            with pytest.raises(ConflictExc) as bulk:
                async with engine.session_factory.begin() as db:
                    await Orders(db).create_many(
                        [
                            Order(id=2, tenant=3, reference="temporary"),
                            Order(id=3, tenant=3, reference="private"),
                        ]
                    )

            error = direct.value
            assert vars(error) == vars(bulk.value)
            assert error.dialect == "sqlite"
            assert error.native_code == 2067
            assert error.columns == ("tenant", "reference")
            assert error.table == table.name
            assert error.constraint is None
            assert isinstance(error.__cause__, NativeIntegrityError)
            assert "private" not in str(error) + repr(vars(error))
            async with engine.session() as db:
                rows = await Orders(db).get_by_ids([1, 2, 3])
                assert [row.id for row in rows] == [1]

    run(exercise())


def test_existing_engine_can_explicitly_enable_translation() -> None:
    async def exercise() -> None:
        native = create_async_engine("sqlite+aiosqlite://")
        try:
            async with Engine(native) as engine:
                table = cast(schema.Table, Order.__table__)
                async with native.begin() as conn:
                    await conn.run_sync(table.create)
                stmt = insert(table).values(id=1, tenant=1, reference="first")
                async with native.begin() as conn:
                    await conn.execute(stmt)

                with pytest.raises(IntegrityError):
                    async with native.begin() as conn:
                        await conn.execute(stmt)

                enable_exceptions(engine.native)
                enable_exceptions(engine.native)
                with pytest.raises(ConflictExc) as failure:
                    async with native.begin() as conn:
                        await conn.execute(stmt)
                assert failure.value.columns == ("id",)
        finally:
            await native.dispose()

    run(exercise())


def test_local_sqlalchemy_errors_can_use_the_same_error_types(tmp_path: Path) -> None:
    async def exercise() -> None:
        url = f"sqlite+aiosqlite:///{tmp_path}/pool.sqlite"
        async with Engine(
            url, pool_size=1, max_overflow=0, pool_timeout=0.01
        ) as engine:
            table = cast(schema.Table, Order.__table__)
            async with engine.native.begin() as conn:
                await conn.run_sync(table.create)
                async with engine.session() as db:
                    with pytest.raises(PoolTimeoutExc), handle_errors():
                        await db.ping()

            async with engine.session() as db:
                assert await Orders(db).get_by_id(1) is None
                with pytest.raises(NoResultExc), handle_errors():
                    result = await db.execute(select(Order))
                    result.scalar_one()

    run(exercise())


def test_native_exception_opt_out_applies_to_user_types() -> None:
    class InvalidValue(ValueError, DontWrapMixin):
        pass

    class RejectValue(TypeDecorator[int]):
        impl = Integer
        cache_ok = True

        def process_bind_param(self, value: int | None, dialect: Dialect) -> int:
            raise InvalidValue("application validation")

    async def exercise() -> None:
        async with Engine("sqlite+aiosqlite://") as engine, engine.session() as db:
            stmt = select(literal(1, type_=RejectValue()))
            with pytest.raises(InvalidValue, match="application validation"):
                await db.execute(stmt)

    run(exercise())
