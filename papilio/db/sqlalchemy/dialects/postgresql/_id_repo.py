from ...orm import Model
from ...repos._id import ReturningIdRepo
from ._repo import Repo


class IdRepo[T: Model](Repo[T], ReturningIdRepo[T]):
    """Combine PostgreSQL writes with the mapped id shortcuts."""
