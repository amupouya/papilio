try:
    from pgvector import (  # pyright: ignore[reportMissingTypeStubs]
        HalfVector,
        SparseVector,
    )
    from pgvector import sqlalchemy as native  # pyright: ignore[reportMissingTypeStubs]
except ModuleNotFoundError as error:
    if error.name != "pgvector":
        raise
    raise ModuleNotFoundError(
        "Install papilio[db-sqlalchemy-pgvector] to use vector columns.",
        name=error.name,
    ) from error

from numpy import float32
from numpy.typing import NDArray

__all__ = ["HalfVector", "NDArray", "SparseVector", "float32", "native"]
