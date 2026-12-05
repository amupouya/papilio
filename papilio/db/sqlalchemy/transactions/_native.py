try:
    from anyio import CancelScope
    from sqlalchemy.ext.asyncio import AsyncSessionTransaction
    from sqlalchemy.orm import SessionTransactionOrigin
except ModuleNotFoundError as error:
    if error.name not in {"anyio", "sqlalchemy"}:
        raise
    raise ModuleNotFoundError(
        "Install papilio[db-sqlalchemy] to use transactions.", name=error.name
    ) from error


__all__ = ["AsyncSessionTransaction", "CancelScope", "SessionTransactionOrigin"]
