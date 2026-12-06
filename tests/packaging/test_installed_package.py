from subprocess import run
from sys import executable


def test_base_package_imports_without_optional_dependencies() -> None:
    script = """
from importlib.metadata import distribution
from importlib.resources import files
from sys import modules, stdlib_module_names

before = set(modules)
import papilio_db
from papilio_db.tools.exceptions import ConflictExc

assert issubclass(ConflictExc, Exception)
loaded = set(modules) - before
roots = {name.partition('.')[0] for name in loaded}
assert roots <= stdlib_module_names | {'papilio_db'}, sorted(roots)
assert files('papilio_db').joinpath('py.typed').is_file()
package = distribution('papilio-db')
assert all(path.parts[0] != 'papilio' for path in package.files or ())
assert set(package.metadata.get_all('Provides-Extra', [])) == {
    'sqlalchemy', 'sqlalchemy-alembic', 'sqlalchemy-dishka', 'sqlalchemy-geo',
    'sqlalchemy-pgvector', 'tortoise', 'tortoise-dishka', 'oxyde', 'oxyde-dishka',
}
assert all('; extra ==' in requirement for requirement in package.requires or ())
assert package.metadata['License-Expression'] == 'MIT'
assert package.entry_points.select(group='console_scripts', name='papilio-alembic')
"""
    run([executable, "-I", "-c", script], check=True)
