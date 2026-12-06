import sys
from collections.abc import Iterable, Iterator
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from pkgutil import walk_packages
from types import ModuleType

type DiscoverySource = str | Path | ModuleType


def _module_name(relative: Path) -> str | None:
    parts = relative.with_suffix("").parts
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    if parts and all(part.isidentifier() for part in parts):
        return ".".join(parts)
    return None


def _python_files(directory: Path, pattern: str) -> Iterator[Path]:
    for file in sorted(directory.rglob(pattern, case_sensitive=True)):
        parts = file.relative_to(directory).with_suffix("").parts
        if file.is_file() and all(part.isidentifier() for part in parts):
            yield file


def from_file(file: str | Path, *, base: str | Path = ".") -> list[str]:
    """Select one Python module by file path relative to an import root."""
    source = Path(file).resolve(strict=True)
    relative = source.relative_to(Path(base).resolve())
    name = _module_name(relative)
    if source.suffix != ".py" or not source.is_file() or name is None:
        raise ValueError(f"Expected a Python module file: {source}")
    return [name]


def _from_directory(path: str | Path, pattern: str, base: str | Path) -> list[str]:
    directory = Path(path).resolve(strict=True)
    if not directory.is_dir():
        raise NotADirectoryError(directory)
    root = Path(base).resolve()
    directory.relative_to(root)
    return [
        name
        for file in _python_files(directory, pattern)
        if (name := _module_name(file.relative_to(root))) is not None
    ]


def from_path(path: str | Path | ModuleType, *, base: str | Path = ".") -> list[str]:
    """Select Python modules under a package or directory recursively."""
    if isinstance(path, ModuleType):
        return [path.__name__, *sorted(_package_names(path))]
    return _from_directory(path, "*.py", base)


def find_files(path: str | Path, *, filename: str, base: str | Path = ".") -> list[str]:
    """Select only modules with the given Python filename under a directory."""
    file = Path(filename)
    if file.name != filename or file.suffix != ".py" or not file.stem.isidentifier():
        raise ValueError(f"Expected a Python filename such as db.py: {filename!r}")
    return _from_directory(path, filename, base)


def handle(*selections: list[str] | tuple[str, ...]) -> list[ModuleType]:
    """Import selected module names once, in selection order."""
    names = dict.fromkeys(name for selection in selections for name in selection)
    return [import_module(name) for name in names]


def _import_file(file: Path) -> ModuleType:
    file = file.resolve()
    for root in sys.path:
        directory = Path(root).resolve()
        if not file.is_relative_to(directory):
            continue
        name = _module_name(file.relative_to(directory))
        if name is None:
            continue
        try:
            spec = find_spec(name)
        except ModuleNotFoundError as error:
            if error.name and (name == error.name or name.startswith(f"{error.name}.")):
                continue
            raise
        if spec is not None and spec.origin and Path(spec.origin).resolve() == file:
            return import_module(name)
    raise ImportError(f"Discovery source {file} must be on the Python import path.")


def _package_names(module: ModuleType) -> Iterator[str]:
    package_paths: Iterable[str] = getattr(module, "__path__", ())
    for entry in walk_packages(package_paths, f"{module.__name__}."):
        yield entry.name


def _package_modules(module: ModuleType) -> Iterator[ModuleType]:
    yield module
    for name in _package_names(module):
        yield import_module(name)


def _path_modules(source: Path) -> Iterator[ModuleType]:
    source = source.resolve(strict=True)
    if source.is_dir():
        for file in _python_files(source, "*.py"):
            yield _import_file(file)
    elif source.suffix == ".py":
        yield _import_file(source)
    else:
        raise ValueError(f"Expected a Python file or directory: {source}")


def discover_modules(*sources: DiscoverySource) -> Iterator[ModuleType]:
    """Import the specified modules, packages, Python files or directories."""
    seen: set[str] = set()
    for source in sources:
        if isinstance(source, ModuleType):
            modules = iter((source,))
        elif isinstance(source, Path):
            modules = _path_modules(source)
        elif not source.strip():
            raise ValueError(
                "A discovery source must name a module, file or directory."
            )
        elif "/" in source or "\\" in source or source.endswith(".py"):
            modules = _path_modules(Path(source))
        else:
            root = import_module(source)
            modules = _package_modules(root)
        for module in modules:
            if module.__name__ not in seen:
                seen.add(module.__name__)
                yield module
