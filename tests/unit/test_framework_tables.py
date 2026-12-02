import subprocess
import sys


def test_bootstrap_has_no_application_modules_tables_or_routers():
    script = """
import sys
from importlib.util import find_spec
from sqlmodel import SQLModel
from papilio.core.bootstrap import Bootstrapper
from papilio.core.config import AppConfig
assert find_spec("papilio.modules") is None
assert AppConfig().modules == []
assert "papilio_projection_versions" not in SQLModel.metadata.tables
bootstrap = Bootstrapper()
bootstrap.load_models()
bootstrap.load_models()
assert not SQLModel.metadata.tables
assert bootstrap.boot_providers() == []
assert bootstrap.boot_routers() == []
assert "papilio.tasks.projection.broker" not in sys.modules
"""
    subprocess.run([sys.executable, "-c", script], check=True)


def test_explicit_table_name_preserves_default_convention():
    script = """
from papilio.infra.db.models import Record

class Media(Record, table=True):
    __tablename__ = "tbl_media"

class ProductCategory(Record, table=True):
    pass

assert Media.__table__.name == "tbl_media"
assert ProductCategory.__table__.name == "tbl_product_categories"
assert "table_name" not in Media.model_fields
assert "table_name" not in Media.__table__.c

"""
    subprocess.run([sys.executable, "-c", script], check=True)
