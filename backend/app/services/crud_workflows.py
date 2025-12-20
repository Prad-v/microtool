from datetime import datetime
from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import WorkflowDefinition, WorkflowVersion


async def list_definitions(session: AsyncSession) -> Iterable[WorkflowDefinition]:
    result = await session.execute(
        select(WorkflowDefinition).options(selectinload(WorkflowDefinition.script))
    )
    return result.scalars().all()


async def get_definition(session: AsyncSession, definition_id: UUID) -> Optional[WorkflowDefinition]:
    result = await session.execute(
        select(WorkflowDefinition)
        .options(selectinload(WorkflowDefinition.script))
        .where(WorkflowDefinition.id == definition_id)
    )
    return result.scalar_one_or_none()


async def get_definition_by_name(session: AsyncSession, name: str) -> Optional[WorkflowDefinition]:
    result = await session.execute(select(WorkflowDefinition).where(WorkflowDefinition.name == name))
    return result.scalar_one_or_none()


async def create_definition(
    session: AsyncSession,
    *,
    name: str,
    description: str | None,
    owner_team: str,
    risk_tier: str | None,
    tags: list[str],
    script_id: UUID | None = None,
    created_by: str | None,
) -> WorkflowDefinition:
    existing = await get_definition_by_name(session, name)
    if existing:
        raise ValueError("Workflow definition name must be unique")

    definition = WorkflowDefinition(
        name=name,
        description=description,
        owner_team=owner_team,
        risk_tier=risk_tier,
        tags=",".join(tags) if tags else "",
        script_id=script_id,
        created_by=created_by,
    )
    session.add(definition)
    await session.flush()
    return definition


async def update_definition(
    session: AsyncSession,
    *,
    definition_id: UUID,
    description: str | None = None,
    risk_tier: str | None = None,
    tags: list[str] | None = None,
    script_id: UUID | None = None,
) -> WorkflowDefinition:
    definition = await get_definition(session, definition_id)
    if not definition:
        raise ValueError("Workflow not found")

    if description is not None:
        definition.description = description
    if risk_tier is not None:
        definition.risk_tier = risk_tier if risk_tier else None
    if tags is not None:
        definition.tags = ",".join(tags) if tags else ""
    if script_id is not None:
        definition.script_id = script_id if str(script_id) else None

    await session.flush()
    return definition


async def create_version(
    session: AsyncSession,
    *,
    definition_id: UUID,
    version: int,
    definition_json: dict,
    actor: str | None,
) -> WorkflowVersion:
    result = await session.execute(
        select(WorkflowVersion).where(
            WorkflowVersion.workflow_definition_id == definition_id, WorkflowVersion.version == version
        )
    )
    if result.scalar_one_or_none():
        raise ValueError("Version already exists")

    record = WorkflowVersion(
        workflow_definition_id=definition_id,
        version=version,
        definition_json=definition_json,
        status="draft",
        published_by=None,
    )
    session.add(record)
    await session.flush()
    return record


async def update_version_status(
    session: AsyncSession,
    *,
    definition_id: UUID,
    version: int,
    status: str,
    actor: str | None,
) -> WorkflowVersion:
    result = await session.execute(
        select(WorkflowVersion).where(
            WorkflowVersion.workflow_definition_id == definition_id, WorkflowVersion.version == version
        )
    )
    record = result.scalar_one_or_none()
    if not record:
        raise ValueError("Version not found")

    record.status = status
    if status == "active":
        record.published_at = datetime.utcnow()
        record.published_by = actor
    await session.flush()
    return record


async def list_versions(session: AsyncSession, definition_id: UUID) -> Iterable[WorkflowVersion]:
    result = await session.execute(
        select(WorkflowVersion).where(WorkflowVersion.workflow_definition_id == definition_id)
    )
    return result.scalars().all()


async def get_version(session: AsyncSession, definition_id: UUID, version: int) -> Optional[WorkflowVersion]:
    result = await session.execute(
        select(WorkflowVersion).where(
            WorkflowVersion.workflow_definition_id == definition_id, WorkflowVersion.version == version
        )
    )
    return result.scalar_one_or_none()

