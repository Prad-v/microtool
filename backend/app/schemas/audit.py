from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class AuditEventOut(BaseModel):
    id: UUID
    ts: datetime
    actor: Optional[str] = None
    event_type: str
    entity_type: str
    entity_id: str
    payload_json: dict | None = None

    class Config:
        from_attributes = True

