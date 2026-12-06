from typing import Any

from ..._native import (
    Connection,
    DowngradeOps,
    DropIndexOp,
    DropTableOp,
    MigrationContext,
    ModifyTableOps,
    Rewriter,
    UpgradeOps,
)

_rewrite = Rewriter()


def _drop_table_indexes(
    context: MigrationContext,
    revision: tuple[str | None, ...],
    changes: UpgradeOps | DowngradeOps,
) -> UpgradeOps | DowngradeOps:
    dropped_tables = {
        (operation.schema, operation.table_name)
        for operation in changes.ops
        if isinstance(operation, DropTableOp)
    }
    for operation in changes.ops:
        if (
            isinstance(operation, ModifyTableOps)
            and (operation.schema, operation.table_name) in dropped_tables
        ):
            # DROP TABLE also removes the indexes, including those used by FKs.
            operation.ops = [
                op for op in operation.ops if not isinstance(op, DropIndexOp)
            ]
    return changes


_rewrite.rewrites(UpgradeOps)(_drop_table_indexes)
_rewrite.rewrites(DowngradeOps)(_drop_table_indexes)


def configure(connection: Connection, options: dict[str, Any]) -> None:
    process_revision = options.get("process_revision_directives")
    options["process_revision_directives"] = (
        _rewrite if process_revision is None else _rewrite.chain(process_revision)
    )
