try:
    from anyio import CancelScope
    from tortoise.config import TortoiseConfig
    from tortoise.context import TortoiseContext
except ModuleNotFoundError as error:
    if error.name not in {"anyio", "tortoise"}:
        raise
    raise ModuleNotFoundError(
        "Install papilio-db[tortoise] to use the Tortoise integration.",
        name=error.name,
    ) from error

__all__ = ["CancelScope", "TortoiseConfig", "TortoiseContext"]
