from copy import copy
from typing import Protocol, cast

from ._native import BaseSchemaEditor, NativeMigration, State


class Migration(NativeMigration):
    """Run a native migration with Oracle's ADD syntax for column changes."""

    async def apply(
        self,
        state: State,
        *,
        dry_run: bool = False,
        schema_editor: BaseSchemaEditor | None = None,
        collect_sql: bool = False,
    ) -> State:
        result = await super().apply(
            state,
            dry_run=dry_run,
            schema_editor=_oracle_editor(schema_editor),
            collect_sql=collect_sql,
        )
        return result

    async def unapply(
        self,
        state: State,
        *,
        dry_run: bool = False,
        schema_editor: BaseSchemaEditor | None = None,
        collect_sql: bool = False,
    ) -> State:
        result = await super().unapply(
            state,
            dry_run=dry_run,
            schema_editor=_oracle_editor(schema_editor),
            collect_sql=collect_sql,
        )
        return result


class _ColumnTemplate(Protocol):
    ADD_FIELD_TEMPLATE: str


def _oracle_editor(editor: BaseSchemaEditor | None) -> BaseSchemaEditor | None:
    if editor is None or editor.client.capabilities.dialect != "oracle":
        return editor
    revision_editor = copy(editor)
    template = cast(_ColumnTemplate, revision_editor)
    template.ADD_FIELD_TEMPLATE = "ALTER TABLE {table} ADD {definition}"
    return revision_editor
