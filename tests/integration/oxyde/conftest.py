from os import getenv
from pathlib import Path

import pytest


@pytest.fixture(params=("sqlite", "postgresql", "mysql"))
def database(request: pytest.FixtureRequest, tmp_path: Path) -> tuple[str, str]:
    backend: str = request.param
    if backend == "sqlite":
        return backend, f"sqlite://{tmp_path / 'database.db'}?mode=rwc"
    url = getenv(f"PAPILIO_TEST_OXYDE_{backend.upper()}_URL")
    if url is None:
        pytest.skip(f"Supply a disposable {backend} database for Oxyde.")
    return backend, url
