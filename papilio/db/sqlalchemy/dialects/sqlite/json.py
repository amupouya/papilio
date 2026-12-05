from typing import Any

from ._native import SQLColumnExpression, TableValuedAlias, func

type _JSONInput = str | bytes | SQLColumnExpression[Any]
_COLUMNS = ("key", "value", "type", "atom", "id", "parent", "fullkey", "path")


def each(value: _JSONInput, path: str = "$") -> TableValuedAlias:
    """Expose SQLite's json_each as a row source for a native statement."""
    expression = func.json_each(value, path)
    return expression.table_valued(*_COLUMNS, joins_implicitly=True)


def tree(value: _JSONInput, path: str = "$") -> TableValuedAlias:
    """Expose SQLite's recursive json_tree as a row source."""
    expression = func.json_tree(value, path)
    return expression.table_valued(*_COLUMNS, joins_implicitly=True)
