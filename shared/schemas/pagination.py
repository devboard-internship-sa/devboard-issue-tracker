from typing import Any, List

from pydantic import BaseModel


class PaginatedResult(BaseModel):
    items: List[Any]
    total: int
    limit: int
    offset: int
