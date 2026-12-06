from collections.abc import Iterator
from sys import modules
from typing import cast

from ....dialects.postgresql._native import native
from ....dialects.postgresql.ext import CreateExtension
from ....dialects.postgresql.ext.permuteseq import PERMUTESEQ_SEQUENCE
from ....orm import schema, types
from ..._native import (
    AddColumnOp,
    AlterColumnOp,
    AutogenContext,
    CreateSequence,
    CreateTableOp,
    DispatchPriority,
    ExecuteSQLOp,
    MigrateOperation,
    ModifyTableOps,
    Plugin,
    PriorityDispatchResult,
    Sequence,
    UpgradeOps,
    renderers,
)

PLUGIN_NAME = "papilio.autogenerate.postgresql"


class _KeepInstalled(MigrateOperation):
    pass


class _InstallSQL(ExecuteSQLOp):
    def reverse(self) -> MigrateOperation:
        return _KeepInstalled()


def _render_keep_installed(
    context: AutogenContext, operation: _KeepInstalled
) -> list[str]:
    return []


renderers.dispatch_for(_KeepInstalled)(_render_keep_installed)


def _extension_types() -> dict[str, tuple[type[object], ...]]:
    extension_types: dict[str, tuple[type[object], ...]] = {
        "citext": (native.CITEXT,),
        "hstore": (native.HSTORE,),
    }
    # A model using an optional type has already imported its native module.
    vector = modules.get("pgvector.sqlalchemy")
    if vector is not None:
        extension_types["vector"] = (
            vector.VECTOR,
            vector.HALFVEC,
            vector.SPARSEVEC,
            vector.BIT,
        )
    spatial = modules.get("geoalchemy2.types")
    if spatial is not None:
        extension_types["postgis"] = (
            spatial.Geometry,
            spatial.Geography,
            spatial.Raster,
        )
        extension_types["postgis_raster"] = (spatial.Raster,)
    return extension_types


def _changed_columns(
    context: AutogenContext, upgrade: UpgradeOps
) -> Iterator[schema.Column[object]]:
    for operation in upgrade.ops:
        if isinstance(operation, CreateTableOp):
            for item in operation.columns:
                if isinstance(item, schema.Column):
                    yield cast(schema.Column[object], item)
        elif isinstance(operation, ModifyTableOps):
            table_key = operation.table_name
            if operation.schema:
                table_key = f"{operation.schema}.{table_key}"
            table = context.table_key_to_table.get(table_key)
            for change in operation.ops:
                if isinstance(change, AddColumnOp):
                    yield change.column
                elif (
                    isinstance(change, AlterColumnOp)
                    and table is not None
                    and (
                        change.modify_type is not None
                        or change.modify_server_default is not False
                    )
                ):
                    yield from (
                        column
                        for column in table.columns
                        if column.name == change.column_name
                    )


def _compare_extensions(
    context: AutogenContext, upgrade: UpgradeOps, schemas: set[str | None]
) -> PriorityDispatchResult:
    connection = context.connection
    if connection is None:
        return PriorityDispatchResult.CONTINUE

    extensions: set[str] = set()
    sequences: dict[tuple[str, str], Sequence] = {}
    extension_types = _extension_types()
    for column in _changed_columns(context, upgrade):
        data_type = column.type
        if isinstance(data_type, types.ARRAY):
            data_type = cast(types.ARRAY[object], data_type).item_type
        for name, candidates in extension_types.items():
            if isinstance(data_type, candidates):
                extensions.add(name)
        sequence = cast(Sequence | None, column.info.get(PERMUTESEQ_SEQUENCE))
        if sequence is not None:
            extensions.add("permuteseq")
            sequences[(sequence.schema or "", sequence.name)] = sequence

    operations: list[MigrateOperation] = []
    for name in sorted(extensions):
        sql = str(CreateExtension(name).compile(dialect=connection.dialect))
        operations.append(_InstallSQL(sql))

    for key in sorted(sequences):
        sequence = sequences[key]
        statement = CreateSequence(sequence, if_not_exists=True)
        sql = str(statement.compile(dialect=connection.dialect))
        operations.append(_InstallSQL(sql.replace(":", r"\:")))

    upgrade.ops[:0] = operations
    return PriorityDispatchResult.CONTINUE


Plugin(PLUGIN_NAME).add_autogenerate_comparator(
    _compare_extensions,
    "schema",
    qualifier="postgresql",
    priority=DispatchPriority.LAST,
)
