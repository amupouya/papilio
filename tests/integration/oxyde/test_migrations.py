from asyncio import run
from os import environ, name
from pathlib import Path
from subprocess import run as run_command
from sys import executable

from papilio_db.oxyde import execute_raw, open_pool
from papilio_db.oxyde.migrations import (
    apply_migrations,
    get_applied_migrations,
    rollback_migrations,
)

MODEL = """\
from papilio_db.oxyde.orm import Field, Model


class Order(Model):
    id: int | None = Field(default=None, db_pk=True)
    number: str = Field(db_unique=True, max_length=32)

    class Meta:
        is_table = True
        table_name = "papilio_oxyde_migrations"
"""

CONFIG = """\
from os import environ

from papilio_db.tools.discovery import find_files

MODELS = find_files("orders", filename="db.py")
DIALECT = environ["OXYDE_TEST_DIALECT"]
DATABASES = {"default": environ["OXYDE_TEST_URL"]}
"""


def test_native_cli_migrates_a_populated_table(
    database: tuple[str, str], tmp_path: Path
) -> None:
    dialect, url = database
    env = environ.copy()
    env["OXYDE_TEST_URL"] = url
    env["OXYDE_TEST_DIALECT"] = "postgres" if dialect == "postgresql" else dialect
    orders = tmp_path / "orders"
    orders.mkdir()
    (orders / "__init__.py").touch()
    model = orders / "db.py"
    model.write_text(MODEL, encoding="utf-8")
    (tmp_path / "oxyde_config.py").write_text(CONFIG, encoding="utf-8")
    cli_name = "oxyde.exe" if name == "nt" else "oxyde"
    cli = Path(executable).with_name(cli_name)

    def command(*args: str) -> str:
        result = run_command(
            [cli, *args], cwd=tmp_path, env=env, capture_output=True, text=True
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    command("makemigrations", "--name", "initial")
    initial_sql = command("sqlmigrate", "0001_initial")
    assert "CREATE TABLE" in initial_sql
    assert "papilio_oxyde_migrations" in initial_sql
    updated = MODEL.replace(
        "    class Meta:", "    memo: str | None = None\n\n    class Meta:"
    )
    model.write_text(updated, encoding="utf-8")
    command("makemigrations", "--name", "add_memo")
    change_sql = command("sqlmigrate", "0002_add_memo")
    assert "ADD COLUMN" in change_sql
    assert "memo" in change_sql
    migrations = str(tmp_path / "migrations")
    placeholder = "$1" if dialect == "postgresql" else "?"
    seed = f"INSERT INTO papilio_oxyde_migrations (number) VALUES ({placeholder})"
    select = "SELECT * FROM papilio_oxyde_migrations"
    alias = "migration_test"

    async def main() -> None:
        async with open_pool(url, name=alias):
            applied = await apply_migrations(migrations, alias, target="0001_initial")
            assert applied == ["0001_initial"]
            await execute_raw(seed, ["existing"], using=alias)
            original = await execute_raw(select, using=alias)
            assert original == [{"id": 1, "number": "existing"}]

        async with open_pool(url, name=alias):
            applied = await apply_migrations(migrations, alias)
            assert applied == ["0002_add_memo"]
            journal = await get_applied_migrations(alias)
            assert journal == ["0001_initial", "0002_add_memo"]
            changed = await execute_raw(select, using=alias)
            assert changed == [{"id": 1, "number": "existing", "memo": None}]

        async with open_pool(url, name=alias):
            rolled_back = await rollback_migrations(1, migrations, alias)
            assert rolled_back == ["0002_add_memo"]
            journal = await get_applied_migrations(alias)
            assert journal == ["0001_initial"]
            restored = await execute_raw(select, using=alias)
            assert restored == original
            rolled_back = await rollback_migrations(1, migrations, alias)
            assert rolled_back == ["0001_initial"]
            journal = await get_applied_migrations(alias)
            assert journal == []

    run(main())
