from ..engine._native import AsyncSession


class QueryRepo:
    """Share a caller-owned session for custom queries across models."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
