import sys
from importlib import import_module
from pathlib import Path
from uuid import uuid4

import pytest

from papilio_db.sqlalchemy.orm import discover_metadata, discover_models


@pytest.fixture
def model_sources(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(sys, "path", [str(tmp_path), *sys.path])
    package = tmp_path / f"discovery_{uuid4().hex}"
    package.mkdir()
    nested = package / "nested"
    nested.mkdir()
    (nested / "__init__.py").touch()
    (package / "__init__.py").write_text("""\
from papilio_db.sqlalchemy.orm import Model, schema

class Base(Model):
    __abstract__ = True
    metadata = schema.MetaData()
""")
    (package / "orders.py").write_text("""\
from papilio_db.sqlalchemy.orm import col
from . import Base

class Order(Base):
    __tablename__ = 'discovered_order'
    id = col.Int(primary_key=True)
""")
    (nested / "items.py").write_text("""\
from papilio_db.sqlalchemy.orm import col
from .. import Base

class Item(Base):
    __tablename__ = 'discovered_item'
    id = col.Int(primary_key=True)
""")
    return package


def test_discovery_imports_a_file_without_loading_its_siblings(
    model_sources: Path,
) -> None:
    file = model_sources / "orders.py"
    models = discover_models(file)
    assert [model.__name__ for model in models] == ["Order"]
    native_module = import_module(f"{model_sources.name}.orders")
    assert discover_models(str(file), native_module.__name__) == (native_module.Order,)
    (metadata,) = discover_metadata(file)
    assert set(metadata.tables) == {"discovered_order"}


def test_discovery_recurses_through_packages_and_directories(
    model_sources: Path,
) -> None:
    models = discover_models(model_sources, model_sources.name)
    assert {model.__name__ for model in models} == {"Item", "Order"}
    (metadata,) = discover_metadata(model_sources.name, model_sources)
    assert set(metadata.tables) == {"discovered_order", "discovered_item"}


def test_discovery_propagates_import_errors(model_sources: Path) -> None:
    broken = model_sources / "broken.py"
    broken.write_text("raise ImportError('broken model dependency')\n")
    with pytest.raises(ImportError, match="broken model dependency"):
        discover_models(model_sources)
    with pytest.raises(ImportError, match="broken model dependency"):
        discover_models(model_sources.name)
