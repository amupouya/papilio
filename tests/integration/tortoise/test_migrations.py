from os import environ, pathsep
from pathlib import Path
from subprocess import run
from sys import executable
from textwrap import dedent
from uuid import uuid4


def test_native_migration_preserves_data(
    tortoise_backend: tuple[str, str], tmp_path: Path
) -> None:
    dialect, url = tortoise_backend
    table = f"tm_{uuid4().hex[:8]}"
    if dialect == "sqlite":
        url = f"sqlite://{tmp_path / 'database.sqlite3'}"
    pythonpath = f"{tmp_path}{pathsep}{environ.get('PYTHONPATH', '')}"
    env = {**environ, "PAPILIO_MIGRATION_URL": url, "PYTHONPATH": pythonpath}
    config = dedent("""
        from os import environ

        from papilio_db.tools.discovery import find_files

        CONFIG = {
            "connections": {"default": environ["PAPILIO_MIGRATION_URL"]},
            "apps": {
                "shop": {
                    "models": find_files(".", filename="db.py"),
                    "default_connection": "default",
                    "migrations": "migrations",
                }
            },
        }
        """)
    (tmp_path / "settings.py").write_text(config)
    models = dedent(f"""
        from papilio_db.tortoise.orm import Model, col

        class Order(Model):
            number = col.Char(24, primary_key=True)

            class Meta(Model.Meta):
                table = "{table}"
        """)
    model_path = tmp_path / "db.py"
    model_path.write_text(models)

    def command(*args: str) -> str:
        result = run(
            [executable, *args],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    def migrate(*args: str) -> str:
        return command("-m", "tortoise", "-c", "settings.CONFIG", *args)

    def use_model(code: str) -> None:
        script = dedent("""
            from asyncio import run
            from db import Order
            from settings import CONFIG
            from papilio_db.tortoise.context import current_db, open_context

            async def check():
                async with open_context(CONFIG):
            """)
        command("-c", f"{script}        {code}\n\nrun(check())")

    migrate("init")
    migrate("makemigrations")
    initial = next((tmp_path / "migrations").glob("0001*.py"))
    assert table in initial.read_text()
    assert table in migrate("sqlmigrate", "shop", initial.stem)
    migrate("migrate")
    use_model("await Order.create(number='already there')")

    model_path.write_text(
        models.replace(
            "    class Meta", "    memo = col.Char(40, null=True)\n\n    class Meta"
        )
    )
    migrate("makemigrations", "--name", "add_memo")
    revision = next((tmp_path / "migrations").glob("0002*.py"))
    source = revision.read_text()
    assert "AddField" in source
    if dialect == "oracle":
        source = source.replace(
            "from tortoise import migrations",
            "from papilio_db.tortoise.dialects.oracle import "
            "Migration as OracleMigration",
        )
        revision.write_text(source.replace("migrations.Migration", "OracleMigration"))
        revision_sql = migrate("sqlmigrate", "shop", revision.stem)
        assert ' ADD "memo"' in revision_sql
    elif dialect == "postgresql":
        source = "from papilio_db.tortoise.migrations import RunSQL\n" + source
        source = source.replace(
            "operations = [",
            "operations = [\n"
            "        RunSQL('CREATE EXTENSION IF NOT EXISTS pg_trgm', reverse_sql=''),",
        )
        revision.write_text(source)
        revision_sql = migrate("sqlmigrate", "shop", revision.stem)
        assert revision_sql.index("CREATE EXTENSION") < revision_sql.index("ADD COLUMN")
    migrate("migrate")
    use_model("assert (await Order.get(number='already there')).memo is None")

    migrate("downgrade", "shop", initial.stem)
    model_path.write_text(models)
    use_model(
        "assert (await Order.get(number='already there')).number == 'already there'"
    )
    if dialect == "postgresql":
        use_model(
            "assert await current_db().execute_query_dict("
            "\"SELECT extname FROM pg_extension WHERE extname = 'pg_trgm'\")"
        )
