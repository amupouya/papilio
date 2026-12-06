import sys
from pathlib import Path
from uuid import uuid4

import pytest

from papilio_db.tools.discovery import find_files, from_file, from_path, handle


def test_selectors_return_module_names_and_handle_imports_only_the_selection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    name = f"discovery_{uuid4().hex}"
    app = tmp_path / name
    orders = app / "orders"
    billing = app / "billing"
    orders.mkdir(parents=True)
    billing.mkdir()
    (orders / "__init__.py").touch()
    order_file = orders / "db.py"
    order_file.write_text("value = 'orders'\n")
    (billing / "db.py").write_text("value = 'billing'\n")
    (orders / "service.py").write_text("raise AssertionError('unexpected import')\n")

    single = from_file(order_file)
    assert single == [f"{name}.orders.db"]
    assert from_file(orders / "__init__.py") == [f"{name}.orders"]
    assert from_path(orders) == [
        f"{name}.orders",
        f"{name}.orders.db",
        f"{name}.orders.service",
    ]
    selected = find_files(app, filename="db.py")
    assert selected == [f"{name}.billing.db", f"{name}.orders.db"]
    assert all(module not in sys.modules for module in selected)

    modules = handle(selected, single)
    assert [module.__name__ for module in modules] == selected
    assert [module.value for module in modules] == ["billing", "orders"]
    assert f"{name}.orders.service" not in sys.modules


def test_find_files_accepts_exact_names_and_an_explicit_import_root(
    tmp_path: Path,
) -> None:
    source = tmp_path / "src"
    app = source / "app"
    app.mkdir(parents=True)
    (app / "models.py").touch()
    (app / "Models.py").touch()
    (app / "other_models.py").touch()

    assert find_files(app, filename="models.py", base=source) == ["app.models"]
    assert find_files(app, filename="db.py", base=source) == []
    with pytest.raises(ValueError, match="Expected a Python filename"):
        find_files(app, filename="*.py", base=source)


def test_from_path_accepts_an_imported_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    name = f"discovery_{uuid4().hex}"
    package = tmp_path / name
    feature = package / "orders"
    feature.mkdir(parents=True)
    (package / "__init__.py").touch()
    (feature / "__init__.py").touch()
    (feature / "models.py").touch()

    (module,) = handle([name])
    names = from_path(module)
    assert names == [name, f"{name}.orders", f"{name}.orders.models"]
    assert f"{name}.orders.models" not in sys.modules
    assert [item.__name__ for item in handle(names)] == names
