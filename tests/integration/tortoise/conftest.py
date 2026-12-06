from os import getenv

import pytest


@pytest.fixture(params=["sqlite", "postgresql", "mysql", "mariadb", "mssql", "oracle"])
def tortoise_backend(request: pytest.FixtureRequest) -> tuple[str, str]:
    backend: str = request.param
    selected = getenv("PAPILIO_TEST_TORTOISE_BACKEND")
    if selected and selected != backend:
        pytest.skip(f"Running the {selected} backend only.")
    if backend == "sqlite":
        return backend, "sqlite://:memory:"
    variable = f"PAPILIO_TEST_TORTOISE_{backend.upper()}_URL"
    url = getenv(variable)
    if url is None:
        if selected == backend:
            pytest.fail(f"{variable} is required for the selected backend.")
        pytest.skip(f"Set {variable} for a live database.")
    return backend, url
