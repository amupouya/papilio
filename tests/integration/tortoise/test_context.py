import sys
from asyncio import sleep
from importlib import import_module
from os import getenv
from pathlib import Path
from typing import cast
from uuid import uuid4

import pytest
from anyio import CancelScope, Event, create_task_group, fail_after, run
from tortoise import fields
from tortoise.context import get_current_context
from tortoise.exceptions import ConfigurationError
from tortoise.models import Model

from papilio_db.tools.discovery import find_files
from papilio_db.tortoise.context import TortoiseConfig, TortoiseContext, open_context
from papilio_db.tortoise.context._native import SQLClient

URL = "sqlite://:memory:"
MODULES = {"models": [__name__]}
MARKER = "SELECT name FROM sqlite_master WHERE name = 'scope_marker'"


class Entry(Model):
    id = fields.IntField(primary_key=True)


async def query(context: TortoiseContext, sql: str) -> list[dict[str, object]]:
    db = cast(SQLClient[object], context.db())
    rows = await db.execute_query_dict(sql)
    return rows


def test_open_context_uses_native_configuration_without_creating_tables() -> None:
    async def exercise() -> None:
        config = TortoiseConfig.from_db_url_and_modules(URL, {"models": [__name__]})
        async with open_context(config) as context:
            assert get_current_context() is context
            assert context.inited
            assert await query(context, "SELECT 1 AS alive") == [{"alive": 1}]
            sql = "SELECT name FROM sqlite_master WHERE name = 'entry'"
            assert await query(context, sql) == []

        assert not context.inited
        assert get_current_context() is None

    run(exercise)


def test_open_context_isolates_connections_and_restores_the_parent() -> None:
    async def exercise() -> None:
        async with open_context(db_url=URL, modules=MODULES) as outer:
            outer_client = outer.db()
            await outer_client.execute_script("CREATE TABLE scope_marker (id INTEGER)")

            inner: TortoiseContext | None = None
            with pytest.raises(RuntimeError, match="application error"):
                async with open_context(db_url=URL, modules=MODULES) as inner:
                    assert get_current_context() is inner
                    assert inner.db() is not outer_client
                    assert await query(inner, MARKER) == []
                    raise RuntimeError("application error")

            assert inner is not None and not inner.inited
            assert get_current_context() is outer
            assert outer.db() is outer_client
            assert await query(outer, MARKER) == [{"name": "scope_marker"}]

    run(exercise)


def test_open_context_closes_after_cancellation() -> None:
    async def exercise() -> None:
        context: TortoiseContext | None = None
        with CancelScope() as cancel:
            async with open_context(db_url=URL, modules=MODULES) as context:
                await query(context, "SELECT 1")
                cancel.cancel()
                await sleep(0)
                pytest.fail("The task did not receive cancellation")

        assert context is not None and not context.inited
        assert get_current_context() is None

    run(exercise)


@pytest.mark.parametrize("as_module", [False, True], ids=["import-path", "module"])
def test_open_context_registers_model_modules(as_module: bool) -> None:
    async def exercise() -> None:
        source = import_module(__name__) if as_module else __name__
        async with open_context(db_url=URL, modules={"models": (source,)}) as context:
            assert context.get_model("models", "Entry") is Entry

    run(exercise)


def test_open_context_accepts_discovery_results(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    app = tmp_path / f"app_{uuid4().hex}"
    for domain, model in (("orders", "Order"), ("billing", "Invoice")):
        folder = app / domain
        folder.mkdir(parents=True)
        (folder / "db.py").write_text(f"""\
from tortoise import fields
from tortoise.models import Model

class {model}(Model):
    id = fields.IntField(primary_key=True)
""")
        (folder / "service.py").write_text(
            "raise AssertionError('unexpected import')\n"
        )
    selected = find_files(app, filename="db.py", base=tmp_path)

    async def exercise() -> None:
        async with open_context(db_url=URL, modules={"models": selected}) as context:
            assert context.get_model("models", "Order").__name__ == "Order"
            assert context.get_model("models", "Invoice").__name__ == "Invoice"

    run(exercise)


def test_concurrent_contexts_keep_connections_and_model_queries_isolated() -> None:
    async def exercise() -> None:
        async with open_context(db_url=URL, modules=MODULES) as parent:
            first_ready, second_ready = Event(), Event()
            first_done = Event()

            async def first() -> None:
                async with open_context(db_url=URL, modules=MODULES) as context:
                    await context.generate_schemas()
                    await Entry.create(id=1)
                    first_ready.set()
                    await second_ready.wait()
                    assert get_current_context() is context
                    assert await query(context, "SELECT id FROM entry") == [{"id": 1}]
                assert get_current_context() is parent
                first_done.set()

            async def second() -> None:
                await first_ready.wait()
                async with open_context(db_url=URL, modules=MODULES) as context:
                    await context.generate_schemas()
                    await Entry.create(id=2)
                    second_ready.set()
                    await first_done.wait()
                    assert get_current_context() is context
                    assert await query(context, "SELECT id FROM entry") == [{"id": 2}]
                assert get_current_context() is parent

            with fail_after(10):
                async with create_task_group() as tasks:
                    tasks.start_soon(first)
                    tasks.start_soon(second)
            assert await query(parent, "SELECT 1 AS alive") == [{"alive": 1}]

    run(exercise)


def test_failed_initialization_restores_the_parent_context() -> None:
    async def exercise() -> None:
        async with open_context(db_url=URL, modules=MODULES) as parent:
            with pytest.raises(ConfigurationError, match="not found"):
                bad_modules = {"models": ["papilio_missing_model_module"]}
                async with open_context(db_url=URL, modules=bad_modules):
                    pytest.fail("The invalid context was opened")
            assert get_current_context() is parent
            assert await query(parent, "SELECT 1 AS alive") == [{"alive": 1}]

    run(exercise)


def test_open_context_connects_to_postgresql() -> None:
    url = getenv("PAPILIO_TEST_TORTOISE_POSTGRESQL_URL")
    if url is None:
        pytest.skip("Set PAPILIO_TEST_TORTOISE_POSTGRESQL_URL for a live database.")

    async def exercise() -> None:
        async with open_context(db_url=url, modules=MODULES) as context:
            assert await query(context, "SELECT 1 AS alive") == [{"alive": 1}]
        assert not context.inited
        assert get_current_context() is None

    run(exercise)
