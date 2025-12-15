from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import WorkflowRun


async def create_run(
    session: AsyncSession,
    *,
    definition_id: UUID,
    version_id: UUID,
    scope: dict | None,
    params: dict | None,
    requested_by: str | None,
) -> WorkflowRun:
    record = WorkflowRun(
        workflow_definition_id=definition_id,
        workflow_version_id=version_id,
        scope_json=scope,
        params_json=params,
        requested_by=requested_by,
        status="pending",
    )
    session.add(record)
    await session.flush()
    return record


async def list_runs(session: AsyncSession) -> Iterable[WorkflowRun]:
    result = await session.execute(select(WorkflowRun))
    return result.scalars().all()


async def get_run(session: AsyncSession, run_id: UUID) -> Optional[WorkflowRun]:
    return await session.get(WorkflowRun, run_id)


async def update_status(
    session: AsyncSession,
    *,
    run_id: UUID,
    status: str,
    temporal_workflow_id: str | None = None,
    temporal_run_id: str | None = None,
) -> WorkflowRun:
    record = await get_run(session, run_id)
    if not record:
        raise ValueError("Run not found")
    record.status = status
    if temporal_workflow_id:
        record.temporal_workflow_id = temporal_workflow_id
    if temporal_run_id:
        record.temporal_run_id = temporal_run_id
    await session.flush()
    return record


async def update_temporal_ids(
    session: AsyncSession,
    *,
    run_id: UUID,
    temporal_workflow_id: str,
    temporal_run_id: str,
) -> WorkflowRun:
    record = await get_run(session, run_id)
    if not record:
        raise ValueError("Run not found")
    record.temporal_workflow_id = temporal_workflow_id
    record.temporal_run_id = temporal_run_id
    await session.flush()
    return record

