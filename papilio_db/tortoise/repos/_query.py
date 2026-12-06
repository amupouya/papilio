from ..context import DBClient


class QueryRepo:
    """Run queries across models on a caller-supplied native connection."""

    def __init__(self, db: DBClient) -> None:
        self.db = db
