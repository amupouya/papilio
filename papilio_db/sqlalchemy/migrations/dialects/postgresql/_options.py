from copy import copy
from functools import cache
from typing import Any

from ..._native import AutogenContext, Connection, Table, text
from ._extensions import PLUGIN_NAME

_OWNED_TABLES = text("""
    SELECT namespace.nspname, relation.relname
    FROM pg_catalog.pg_depend AS dependency
    JOIN pg_catalog.pg_class AS relation ON relation.oid = dependency.objid
    JOIN pg_catalog.pg_namespace AS namespace ON namespace.oid = relation.relnamespace
    WHERE dependency.classid = 'pg_catalog.pg_class'::regclass
      AND dependency.refclassid = 'pg_catalog.pg_extension'::regclass
      AND dependency.deptype = 'e'
      AND dependency.objsubid = 0
""")


def _render_type(kind: str, obj: object, context: AutogenContext) -> str | bool:
    if kind == "type":
        module = type(obj).__module__
        if module.startswith(("pgvector.sqlalchemy.", "geoalchemy2.")):
            context.imports.add(f"import {module}")
        if module.startswith("geoalchemy2.") and getattr(obj, "spatial_index", False):
            # Alembic writes the spatial index as a separate operation.
            spatial_type: Any = copy(obj)
            spatial_type.spatial_index = False
            return f"{module}.{spatial_type!r}"
    return False


def configure(connection: Connection, options: dict[str, Any]) -> None:
    plugins = options.get("autogenerate_plugins")
    if plugins is None:
        plugins = ("alembic.autogenerate.*",)
    options["autogenerate_plugins"] = [*plugins, PLUGIN_NAME]
    if options.get("render_item") is None:
        options["render_item"] = _render_type

    include = options.get("include_object")

    @cache
    def owned_tables() -> set[tuple[str, str]]:
        return {(row[0], row[1]) for row in connection.execute(_OWNED_TABLES)}

    def include_object(
        obj: object, name: str, kind: str, reflected: bool, compare_to: object
    ) -> bool:
        if isinstance(obj, Table):
            schema = obj.schema or connection.dialect.default_schema_name
            if (schema, name) in owned_tables():
                return False
        return (
            include(obj, name, kind, reflected, compare_to)
            if include is not None
            else True
        )

    options["include_object"] = include_object
