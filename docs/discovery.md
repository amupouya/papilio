# Discover models across feature modules

Use explicit module names when the application knows which features to load.
For feature directories that follow a filename convention, import the
selectors from `papilio_db.tools.discovery`. They work at application
startup and during migration configuration.

| Selector | Result |
| --- | --- |
| `from_file(path, base=".")` | One dotted module name for a Python file |
| `from_path(package_or_path, base=".")` | Dotted names from an imported package or a directory tree |
| `find_files(path, filename="db.py", base=".")` | Dotted names for files with that exact filename in the directory tree |
| `handle(*selections)` | Imported modules in selection order, with duplicate names removed |

For example, consider this directory structure.

```text
src/
  shop/
    billing/
      models.py
    customers/
      db.py
      routes.py
    orders/
      db.py
      routes.py
```

Run from the project root and make `src` an import root, for example by
installing the application or using `PYTHONPATH=src` for a local run.
This prints two feature modules, then imports those modules and the
explicit billing module.

```python
from papilio_db.tools.discovery import find_files, from_file, handle

billing = from_file("src/shop/billing/models.py", base="src")
features = find_files("src/shop", filename="db.py", base="src")
print(features)
modules = handle(billing, features)
print([module.__name__ for module in modules])
```

```text
['shop.customers.db', 'shop.orders.db']
['shop.billing.models', 'shop.customers.db', 'shop.orders.db']
```

For an importable package, pass the package itself.

```python
from shop import orders

from papilio_db.tools.discovery import from_path, handle

modules = handle(from_path(orders))
```

Package discovery uses Python's `pkgutil` and includes the package itself.
Recursive selection may import subpackages to find their child modules.

Directory selections are sorted by path. Use `base` to identify the import
root that determines the dotted names. Filesystem selectors produce names
without loading the selected modules. `handle()` imports them, so module-level
code runs at that point and import errors propagate.

## Pass the selection to your integration

| Integration | Where the selection goes |
| --- | --- |
| SQLAlchemy | Pass the loaded modules to `discover_models(*modules)` or `discover_metadata(*modules)`. In Alembic, use `run_migrations(discover=modules)` to use their native metadata. |
| Tortoise | Pass the selected names in an app's `models` list or as the app's value in `open_context(modules={"shop": names}, ...)`. |
| Oxyde | Assign the selected names to `MODELS` in `oxyde_config.py`. Oxyde imports them when it generates migrations. |

Keep migration discovery and runtime registration pointed at the same
feature set so migrations cover the models the application uses.
[SQLAlchemy discovery options](migrations.md#discover-models)
· [Tortoise configuration](tortoise.md#migrations-and-discovery)
· [Oxyde configuration](oxyde.md#migrations-and-discovery)
