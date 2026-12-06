from re import compile

from ...tools.exceptions import CheckExc, DatabaseExc, QueryTimeoutExc
from .mysql import decode_mysql

_CHECK = compile(r"CONSTRAINT `([\w$]+)` failed for `([\w$]+)`\.`([\w$]+)`")
_CODES: dict[int, type[DatabaseExc]] = {1969: QueryTimeoutExc, 4025: CheckExc}


def decode(error: BaseException, fallback: type[DatabaseExc]) -> DatabaseExc:
    return decode_mysql(error, fallback, "mariadb", _CODES, _CHECK)
