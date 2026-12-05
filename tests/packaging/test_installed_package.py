from subprocess import run
from sys import executable


def test_base_package_imports_without_optional_dependencies() -> None:
    script = """
from importlib.metadata import distribution
from importlib.resources import files
from sys import modules, stdlib_module_names

before = set(modules)
import papilio.db

loaded = set(modules) - before
roots = {name.partition('.')[0] for name in loaded}
assert roots <= stdlib_module_names | {'papilio'}, sorted(roots)
assert files('papilio').joinpath('py.typed').is_file()
package = distribution('papilio')
assert 'db-sqlalchemy' in package.metadata.get_all('Provides-Extra', [])
assert 'db-sqlalchemy-dishka' in package.metadata.get_all('Provides-Extra', [])
assert all('; extra ==' in requirement for requirement in package.requires or ())
assert package.metadata['License-Expression'] == 'MIT'
"""
    run([executable, "-I", "-c", script], check=True)
