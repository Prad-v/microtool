from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class ApprovalCreate(BaseModel):
    workflow_run_id: UUID
    gate_name: str
    required_groups: list[str] = []
    quorum: int = 1
    expires_at: Optional[datetime] = None


class ApprovalDecision(BaseModel):
    decision: str  # approve | reject | break_glass
    actor: Optional[str] = None
    reason: Optional[str] = None


class ApprovalOut(BaseModel):
    id: UUID
    workflow_run_id: UUID
    gate_name: str
    required_groups: list[str]
    quorum: int
    status: str
    requested_at: datetime
    expires_at: Optional[datetime]
    decisions_json: dict | None

    class Config:
        from_attributes = True

