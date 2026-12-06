from typing import Any

from ....orm import schema
from ..._native import (
    AutogenContext,
    Connection,
    DropColumnOp,
    MigrationContext,
    Rewriter,
    renderers,
)


class _DropDefaultColumn(DropColumnOp):
    pass


_rewrite = Rewriter()


def _drop_default(
    context: MigrationContext, revision: tuple[str | None, ...], operation: DropColumnOp
) -> DropColumnOp:
    column = operation.to_column(context)
    if not isinstance(column.server_default, schema.DefaultClause):
        return operation
    drop = _DropDefaultColumn.from_column_and_tablename(
        operation.schema, operation.table_name, column
    )
    drop.if_exists = operation.if_exists
    return drop


def _render_drop_default(context: AutogenContext, operation: _DropDefaultColumn) -> str:
    render_drop = renderers.dispatch(DropColumnOp)
    statement: str = render_drop(context, operation)
    return f"{statement.removesuffix(')')}, mssql_drop_default=True)"


_rewrite.rewrites(DropColumnOp)(_drop_default)
renderers.dispatch_for(_DropDefaultColumn)(_render_drop_default)


def configure(connection: Connection, options: dict[str, Any]) -> None:
    process_revision = options.get("process_revision_directives")
    options["process_revision_directives"] = (
        _rewrite if process_revision is None else _rewrite.chain(process_revision)
    )
