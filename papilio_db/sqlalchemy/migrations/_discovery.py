from collections.abc import Sequence
from pathlib import Path
from types import ModuleType

from ..._internal.discovery import DiscoverySource, find_files, from_path, handle
from ..orm import discover_metadata
from ._native import MetaData, context


def _cli_sources() -> list[DiscoverySource]:
    sources: list[DiscoverySource] = []
    paths: list[str] = []
    filename: str | None = None
    for argument in context.get_x_argument(as_dictionary=False):
        name, _, value = argument.partition("=")
        if name == "models":
            sources.append(value)
        elif name == "models_path":
            if not value:
                raise ValueError("models_path requires a directory.")
            paths.append(value)
        elif name == "models_filename":
            filename = value

    if filename is not None and not paths:
        raise ValueError("models_filename requires at least one models_path.")
    if paths:
        selections = [
            from_path(path) if filename is None else find_files(path, filename=filename)
            for path in paths
        ]
        modules = handle(*selections)
        if not modules:
            raise ValueError(f"No Python modules found in: {', '.join(paths)}")
        sources.extend(modules)
    return sources


def migration_metadata(
    metadata: MetaData | Sequence[MetaData] | None,
    discover: DiscoverySource | Sequence[DiscoverySource],
) -> MetaData | Sequence[MetaData] | None:
    sources = (
        [discover] if isinstance(discover, (str, Path, ModuleType)) else list(discover)
    )
    sources.extend(_cli_sources())
    if not sources:
        return metadata

    discovered = discover_metadata(*sources)
    if not discovered:
        raise ValueError(
            f"No mapped SQLAlchemy tables found in: {', '.join(map(str, sources))}"
        )

    explicit = (metadata,) if isinstance(metadata, MetaData) else metadata or ()
    return tuple(dict.fromkeys((*explicit, *discovered)))
