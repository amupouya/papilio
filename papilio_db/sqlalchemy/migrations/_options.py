from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TextIO

from alembic.runtime.environment import (
    CompareServerDefault,
    CompareType,
    IncludeNameFn,
    IncludeObjectFn,
    OnVersionApplyFn,
    ProcessRevisionDirectiveFn,
    RenderItemFn,
)
from typing_extensions import TypedDict


class MigrationOptions(TypedDict, total=False, extra_items=object):
    """Alembic context options for the application's migration environment."""

    dialect_name: str | None
    dialect_opts: dict[str, Any] | None
    transactional_ddl: bool | None
    transaction_per_migration: bool
    output_buffer: TextIO | None
    starting_rev: str | None
    tag: str | None
    template_args: dict[str, Any] | None
    render_as_batch: bool
    include_name: IncludeNameFn | None
    include_object: IncludeObjectFn | None
    include_schemas: bool
    process_revision_directives: ProcessRevisionDirectiveFn | None
    compare_type: bool | CompareType
    compare_server_default: bool | CompareServerDefault
    render_item: RenderItemFn | None
    literal_binds: bool
    upgrade_token: str
    downgrade_token: str
    alembic_module_prefix: str
    sqlalchemy_module_prefix: str
    user_module_prefix: str | None
    on_version_apply: OnVersionApplyFn | Sequence[OnVersionApplyFn] | None
    autogenerate_plugins: Sequence[str] | None
    version_table: str
    version_table_schema: str | None
    version_table_pk: bool
