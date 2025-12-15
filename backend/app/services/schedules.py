from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Schedule


async def create_schedule(
    session: AsyncSession,
    *,
    name: str,
    owner_team: str | None,
    workflow_definition_id: UUID,
    workflow_version_id: UUID,
    scope: dict | None,
    params: dict | None,
    type: str,
    start_at,
    cron_expr: str | None,
    interval_seconds: int | None,
    overlap_policy: str,
    blackout_policy: dict | None,
    created_by: str | None,
) -> Schedule:
    record = Schedule(
        name=name,
        owner_team=owner_team,
        workflow_definition_id=workflow_definition_id,
        workflow_version_id=workflow_version_id,
        scope_json=scope,
        params_json=params,
        type=type,
        start_at=start_at,
        cron_expr=cron_expr,
        interval_seconds=interval_seconds,
        overlap_policy=overlap_policy,
        blackout_policy_json=blackout_policy,
        state="active",
        created_by=created_by,
    )
    session.add(record)
    await session.flush()
    return record


async def list_schedules(session: AsyncSession) -> Iterable[Schedule]:
    result = await session.execute(select(Schedule).order_by(Schedule.created_at.desc()))
    return result.scalars().all()


async def get_schedule(session: AsyncSession, schedule_id: UUID) -> Optional[Schedule]:
    return await session.get(Schedule, schedule_id)


async def update_state(session: AsyncSession, schedule_id: UUID, state: str) -> Schedule:
    record = await get_schedule(session, schedule_id)
    if not record:
        raise ValueError("Schedule not found")
    record.state = state
    await session.flush()
    return record


async def delete_schedule(session: AsyncSession, schedule_id: UUID) -> None:
    record = await get_schedule(session, schedule_id)
    if record:
        await session.delete(record)

