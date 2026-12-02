from papilio.infra.es.store import ESStore
from papilio.infra.db.repos.postgresql import PGIdRepo
from <<PKG>>.<<M>>.domain.documents import <<P>>Document
from <<PKG>>.<<M>>.<<MODELS>> import <<P>>


class <<P>>Repo(PGIdRepo[<<P>>]):
    model = <<P>>


class <<P>>ESStore(ESStore[<<P>>Document]):
    document = <<P>>Document
