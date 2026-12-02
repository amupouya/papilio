from papilio.infra.db.tools.decorators import transactional
from <<PKG>>.<<M>>.domain.dtos import <<P>>Create
from <<PKG>>.<<M>>.<<MODELS>> import <<P>>
from <<PKG>>.<<M>>.infra.repo import <<P>>Repo


class <<P>>CreateCommand:
    def __init__(self, repo: <<P>>Repo) -> None:
        self.repo = repo

    @transactional
    async def execute(self, data: <<P>>Create) -> <<P>>:
        return await self.repo.create(<<P>>.model_validate(data.to_row()))
