<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo-light.png" width="600" alt="Papilio logo">
  </picture>
  <h1>Papilio</h1>
  <p>Reusable tools for Python services, workers, and applications.</p>
  <p><a href="CHANGELOG.md">6.0.0.dev1</a> · Python 3.13+ · <a href="LICENSE">MIT</a> · <a href="README.fa.md">فارسی</a></p>
</div>

Papilio brings together tools that recur across Python projects, such as database
transactions, routing defaults, input validation, and discovery. Each integration
has a direct API. Where a capability manages a resource, an optional Dishka
provider will let the application inject that same resource.

## Install the development package

Version `6.0.0.dev1` provides the base package and the `papilio.db` import.
Database and web APIs are still in development. From a checkout, with Python
3.13 or newer, run the following in a virtual environment.

```sh
python -m pip install .
python -I -c "from importlib.metadata import version; import papilio.db; print(version('papilio'))"
```

The command prints `6.0.0.dev1`.

[Installation guide](docs/README.md) · [Contributing](CONTRIBUTING.md)
