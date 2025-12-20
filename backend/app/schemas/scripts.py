from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ScriptCreate(BaseModel):
    """Schema for creating a new script."""
    name: str
    description: Optional[str] = None
    language: str = "python"  # python | typescript
    code: str
    input_schema: Optional[dict[str, Any]] = None
    output_schema: Optional[dict[str, Any]] = None
    owner_team: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class ScriptUpdate(BaseModel):
    """Schema for updating an existing script."""
    name: Optional[str] = None
    description: Optional[str] = None
    code: Optional[str] = None
    input_schema: Optional[dict[str, Any]] = None
    output_schema: Optional[dict[str, Any]] = None
    owner_team: Optional[str] = None
    tags: Optional[list[str]] = None


class ScriptOut(BaseModel):
    """Schema for script response."""
    id: UUID
    name: str
    description: Optional[str] = None
    language: str
    code: str
    input_schema: Optional[dict[str, Any]] = None
    output_schema: Optional[dict[str, Any]] = None
    owner_team: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    is_published: str
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None

    class Config:
        from_attributes = True


class ScriptRunRequest(BaseModel):
    """Schema for running a script."""
    input: Optional[dict[str, Any]] = Field(default_factory=dict)


class ScriptExecutionOut(BaseModel):
    """Schema for script execution response."""
    id: UUID
    script_id: UUID
    input_json: Optional[dict[str, Any]] = None
    output_json: Optional[dict[str, Any]] = None
    logs: Optional[str] = None
    status: str
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime
    requested_by: Optional[str] = None
    temporal_workflow_id: Optional[str] = None
    temporal_run_id: Optional[str] = None

    class Config:
        from_attributes = True
