import os
import subprocess
import sys
from uuid import uuid4

import pytest
import yaml

from papilio.scaffolding import modules, project
from papilio.scaffolding.options import Infrastructure


@pytest.mark.parametrize("cqrs", [False, True])
def test_generated_sql_routes_and_query_tools(tmp_path, cqrs):
    dsn = os.environ.get("PAPILIO_TEST_POSTGRESQL_URL")
    if not dsn:
        pytest.skip("Set PAPILIO_TEST_POSTGRESQL_URL for scaffold SQL checks")
    root = tmp_path / "shop"
    project.write(
        root, "shop", "Shop", cqrs=cqrs, infra=(Infrastructure.POSTGRESQL,)
    )
    target = modules.write(
        root / "shop/modules",
        "shop.modules",
        "product",
        cqrs=cqrs,
        mcp=True,
    )
    main_file = root / "shop/main.py"
    main_file.write_text(
        main_file.read_text().replace(
            "create_app(settings,", "create_app(settings, mcp=True,"
        )
    )
    config = yaml.safe_load((root / "config.yml").read_text())
    config["db"]["dsn"] = dsn
    (root / "config.yml").write_text(yaml.safe_dump(config))
    model = target / "domain/db.py"
    source = model.read_text().replace(
        '"tbl_products"', f'"scaffold_{uuid4().hex}"'
    )
    model.write_text(source + "    name: str\n    internal: str = 'private'\n")
    output = target / "app/results.py"
    output.write_text(output.read_text() + "    name: str\n")
    (target / "domain/dtos.py").write_text(
        "from papilio.schemas.inputs import BaseDTO\n"
        "class ProductCreate(BaseDTO):\n    name: str\n"
        "class ProductUpdate(BaseDTO):\n    name: str | None = None\n"
    )
    script = """
import asyncio
from unittest.mock import AsyncMock
from sqlalchemy import event
from httpx import AsyncClient, ASGITransport
from papilio.core.bootstrap import Bootstrapper
from papilio.infra.db.connection import DBConnection
from papilio.infra.db.uow import PGUnitOfWork

Bootstrapper.boot_es_indices = AsyncMock()
from shop.main import app
from shop.modules.products.domain.db import Product

if CQRS:
    from shop.modules.products.infra.repo import ProductESStore

    class Hit:
        def to_dict(self):
            return {"name": "read model"}

    class Search:
        def __getitem__(self, page):
            assert page == slice(0, 20)
            return self

        async def execute(self):
            return [Hit()]

    ProductESStore.search = lambda self: Search()


async def main():
    async with app.router.lifespan_context(app):
        database = await app.state.dishka_container.get(
            DBConnection[PGUnitOfWork]
        )
        async with database.engine.begin() as conn:
            await conn.run_sync(Product.__table__.create)
        statements = []
        event.listen(
            database.engine.sync_engine,
            "before_cursor_execute",
            lambda conn, cursor, stmt, params, context, many: (
                statements.append(stmt)
            ),
        )
        try:
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.post(
                    "/products", json={"name": "first"}
                )
                assert response.status_code == 201, response.text
                assert "internal" not in response.json()["data"]
                key = response.json()["data"]["id"]
                assert len(statements) == 1 and statements[0].startswith(
                    "INSERT"
                )
                tool_result = await app.state.mcp_server.call_tool(
                    "products_get", {"id": key}
                )
                assert tool_result.structured_content["id"] == key
                assert tool_result.structured_content["name"] == "first"
                assert "internal" not in tool_result.structured_content
                statements.clear()
                response = await client.patch(
                    f"/products/{key}", json={"name": "second"}
                )
                assert response.status_code == 200, response.text
                assert response.json()["data"]["name"] == "second"
                assert len(statements) == 1 and statements[0].startswith(
                    "UPDATE"
                )
                response = await client.get(f"/products/{key}")
                assert response.json()["data"]["name"] == "second"
                statements.clear()
                response = await client.delete(f"/products/{key}")
                assert response.json() == 1
                assert len(statements) == 1 and statements[0].startswith(
                    "DELETE"
                )
                assert (
                    await client.get(f"/products/{key}")
                ).status_code == 404
                if CQRS:
                    response = await client.get("/products/search")
                    assert response.status_code == 200, response.text
                    assert response.json() == [{"name": "read model"}]
        finally:
            async with database.engine.begin() as conn:
                await conn.run_sync(Product.__table__.drop)


asyncio.run(main())
""".replace("CQRS", repr(cqrs))
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=root,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
