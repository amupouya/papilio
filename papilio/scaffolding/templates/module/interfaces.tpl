from typing import Protocol

from <<PKG>>.<<M>>.domain.dtos import <<P>>Create, <<P>>Update
from <<PKG>>.<<M>>.<<MODELS>> import <<P>>


class I<<P>>Service(Protocol):
    async def create(self, data: <<P>>Create) -> <<P>>: ...

    async def update(self, id: int, data: <<P>>Update) -> <<P>>: ...

    async def get_by_id(self, id: int) -> <<P>>: ...

    async def remove(self, id: int) -> int: ...
