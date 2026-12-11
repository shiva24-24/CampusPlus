"""Department reference schema."""

from typing import Optional
from pydantic import BaseModel


class DepartmentOut(BaseModel):
    id: int
    name: str
    code: str
    description: Optional[str] = None

    model_config = {"from_attributes": True}
