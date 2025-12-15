from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, field_validator


class ScheduleCreate(BaseModel):
    name: str
    owner_team: Optional[str] = None
    workflow_definition_id: UUID
    workflow_version_id: UUID
    scope: dict[str, Any] | None = None
    params: dict[str, Any] | None = None
    type: str  # one_time | cron | interval
    start_at: Optional[datetime] = None
    cron_expr: Optional[str] = None
    interval_seconds: Optional[int] = None
    overlap_policy: str = "skip"
    blackout_policy: dict | None = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, v):
        if v not in {"one_time", "cron", "interval"}:
            raise ValueError("type must be one_time|cron|interval")
        return v


class ScheduleOut(BaseModel):
    id: UUID
    name: str
    owner_team: Optional[str]
    workflow_definition_id: UUID
    workflow_version_id: UUID
    scope_json: dict | None
    params_json: dict | None
    type: str
    start_at: Optional[datetime]
    cron_expr: Optional[str]
    interval_seconds: Optional[int]
    overlap_policy: str
    blackout_policy_json: dict | None
    state: str
    temporal_schedule_id: Optional[str]
    created_at: datetime
    created_by: Optional[str]

    class Config:
        from_attributes = True

