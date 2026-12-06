try:
    from dishka import Provider, Scope
except ModuleNotFoundError as error:
    if error.name != "dishka":
        raise
    raise ModuleNotFoundError(
        "Install papilio-db[oxyde-dishka] to use the Oxyde Dishka provider.",
        name=error.name,
    ) from error

__all__ = ["Provider", "Scope"]
