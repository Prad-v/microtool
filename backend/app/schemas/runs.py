from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel


class RunCreate(BaseModel):
    workflow_definition_id: UUID
    workflow_version_id: UUID
    scope: dict[str, Any] | None = None
    params: dict[str, Any] | None = None
    reason: Optional[str] = None
    lock_key: Optional[str] = None


class RunOut(BaseModel):
    id: UUID
    workflow_definition_id: UUID
    workflow_version_id: UUID
    requested_by: Optional[str] = None
    requested_at: datetime
    scope: dict | None = None
    params: dict | None = None
    status: str
    temporal_namespace: Optional[str] = None
    temporal_workflow_id: Optional[str] = None
    temporal_run_id: Optional[str] = None

    class Config:
        from_attributes = True

