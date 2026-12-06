from typing import Any

from ..._native import Connection


def configure(connection: Connection, options: dict[str, Any]) -> None:
    options.setdefault("render_as_batch", True)
