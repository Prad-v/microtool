from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class WorkflowDefinitionCreate(BaseModel):
    name: str
    description: Optional[str] = None
    owner_team: str
    risk_tier: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    script_id: Optional[UUID] = None


class WorkflowDefinitionUpdate(BaseModel):
    description: Optional[str] = None
    risk_tier: Optional[str] = None
    tags: Optional[list[str]] = None
    script_id: Optional[UUID] = None


class WorkflowDefinitionOut(BaseModel):
    id: UUID
    name: str
    description: Optional[str] = None
    owner_team: str
    risk_tier: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    script_id: Optional[UUID] = None
    script_name: Optional[str] = None
    created_at: datetime
    created_by: Optional[str] = None

    class Config:
        from_attributes = True


class WorkflowVersionCreate(BaseModel):
    version: int
    definition_json: dict


class WorkflowVersionOut(BaseModel):
    id: UUID
    workflow_definition_id: UUID
    version: int
    definition_json: dict
    status: str
    published_at: Optional[datetime] = None
    published_by: Optional[str] = None

    class Config:
        from_attributes = True

