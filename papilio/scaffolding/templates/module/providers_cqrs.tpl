from dishka import Provider, Scope, provide

from <<PKG>>.<<M>>.app.commands import <<P>>CreateCommand
from <<PKG>>.<<M>>.app.queries import <<P>>SearchQuery
from <<PKG>>.<<M>>.app.services import <<P>>Service
from <<PKG>>.<<M>>.infra.repo import (
    <<P>>ESStore,
    <<P>>Repo,
)
from <<PKG>>.<<M>>.interfaces import I<<P>>Service


class <<P>>Provider(Provider):
    scope = Scope.REQUEST

    <<S>>_repo = provide(<<P>>Repo)
    <<S>>_es_store = provide(<<P>>ESStore)
    <<S>>_service = provide(<<P>>Service, provides=I<<P>>Service)

    create_command = provide(<<P>>CreateCommand)
    search_query = provide(<<P>>SearchQuery)
