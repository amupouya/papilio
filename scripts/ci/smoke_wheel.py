"""Exercise a base-only wheel installation from outside the checkout."""

import subprocess
import sys
import tempfile
from dataclasses import is_dataclass
from importlib.util import find_spec
from pathlib import Path

import papilio
from papilio.schemas.results import DeleteResult, PatchResult


def main() -> None:
    assert (
        Path(papilio.__file__)
        .resolve()
        .is_relative_to(Path(sys.prefix).resolve())
    )
    value, patch = object(), object()
    result = PatchResult(affected=1, value=value, patch=patch)
    assert (
        is_dataclass(result)
        and result.value is value
        and result.patch is patch
    )
    assert DeleteResult(affected=0, value=None).value is None
    assert find_spec("mcp") is None
    assert find_spec("papilio.function_tools") is None
    with tempfile.TemporaryDirectory() as directory:
        subprocess.run(
            [str(Path(sys.executable).with_name("papilio")), "--help"],
            cwd=directory,
            check=True,
        )
        subprocess.run(
            [sys.executable, "-m", "papilio.cli", "run", "--help"],
            cwd=directory,
            check=True,
        )
        from papilio.scaffolding.project import write

        write(Path(directory), "sample", "Sample")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "papilio.cli",
                "module",
                "health",
                "--plain",
            ],
            cwd=directory,
            check=True,
        )
        target = Path(directory) / "sample/modules/health"
        for relative, before, after in (
            (
                "domain/dtos.py",
                "class HealthInput(BaseDTO): ...",
                "class HealthInput(BaseDTO):\n    message: str",
            ),
            (
                "app/results.py",
                "class HealthOut(BaseOutput): ...",
                "class HealthOut(BaseOutput):\n    message: str",
            ),
            (
                "app/services.py",
                "return HealthOut()",
                "return HealthOut(message=data.message)",
            ),
        ):
            path = target / relative
            source = path.read_text()
            assert before in source
            path.write_text(source.replace(before, after))
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
import asyncio
from sample.main import app
from sample.modules.health.domain.dtos import HealthInput
from sample.modules.health.interfaces import IHealthService

assert app.title == "Sample"
assert app.openapi()["info"]["title"] == "Sample"
async def run():
    async with app.router.lifespan_context(app):
        async with app.state.dishka_container() as scope:
            service = await scope.get(IHealthService)
            data = HealthInput(message="native service result")
            result = await service.run(data)
            assert result.message == "native service result"

asyncio.run(run())
""",
            ],
            cwd=directory,
            check=True,
        )
    print(
        "Installed base wheel, CLI, templates, "
        "optional boundaries, result dataclasses and app passed"
    )


if __name__ == "__main__":
    main()
