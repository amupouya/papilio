try:
    import geoalchemy2 as native  # pyright: ignore[reportMissingTypeStubs]
    from geoalchemy2.elements import RasterElement, WKBElement, WKTElement
except ModuleNotFoundError as error:
    if error.name != "geoalchemy2":
        raise
    raise ModuleNotFoundError(
        "Install papilio[db-sqlalchemy-geo] to use spatial columns.", name=error.name
    ) from error

__all__ = ["RasterElement", "WKBElement", "WKTElement", "native"]
