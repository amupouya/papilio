try:
    from anyio import CancelScope
    from oxyde.db import (
        AsyncTransaction,
        atomic,
        get_active_transaction,
        get_transaction_depth,
    )
except ModuleNotFoundError as error:
    if error.name not in {"anyio", "oxyde"}:
        raise
    raise ModuleNotFoundError(
        "Install papilio-db[oxyde] to use the Oxyde integration.", name=error.name
    ) from error

__all__ = [
    "AsyncTransaction",
    "CancelScope",
    "atomic",
    "get_active_transaction",
    "get_transaction_depth",
]
