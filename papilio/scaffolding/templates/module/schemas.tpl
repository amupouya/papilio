from datetime import datetime

from papilio.schemas.outputs import BaseOutput


class <<P>>Out(BaseOutput):
    id: int
    created_at: datetime | None
    updated_at: datetime | None
