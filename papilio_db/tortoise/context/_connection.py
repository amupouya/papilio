from ._native import ConfigurationError, DBClient, get_current_context


def current_db(connection_name: str | None = None) -> DBClient:
    """Resolve the current native connection, including an active transaction."""
    context = get_current_context()
    if context is None:
        raise ConfigurationError(
            "Open a Tortoise context before accessing the database."
        )
    return context.db(connection_name)
