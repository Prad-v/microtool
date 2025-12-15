from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ToolCreate(BaseModel):
    name: str
    image: str
    description: Optional[str] = None
    input_schema: dict | None = None
    output_schema: dict | None = None


class ToolOut(BaseModel):
    id: UUID
    name: str
    image: str
    description: Optional[str]
    input_schema: dict | None
    output_schema: dict | None
    created_at: datetime

    class Config:
        from_attributes = True

